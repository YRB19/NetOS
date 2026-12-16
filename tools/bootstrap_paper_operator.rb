# Frozen native-Mac operator bootstrap. No runtime dependencies, grants or orders.
# Run a verified operator-owned copy with system Ruby, --disable-gems, and a clean
# environment (see docs/paper-operator-setup.md). Ruby is used for this one-off
# host ceremony because this Mac's Xcode Python has a group-writable ancestor.
# The clean-environment launcher disables gems. Exclude site libraries before
# loading helpers so no /Library or user-installed Ruby code enters the ceremony.
$LOAD_PATH.select! { |path| path.start_with?('/System/Library/Frameworks/Ruby.framework/') }
require 'json'
require 'digest'
require 'pathname'
require 'optparse'
require 'time'
require 'timeout'

class BootstrapError < StandardError; end

def destination(value)
  path = Pathname.new(value).expand_path
  raise BootstrapError, 'canonical absolute destination required' unless value == path.to_s
  raise BootstrapError, 'destination exists; refusing overwrite' if path.exist? || path.symlink?
  raise BootstrapError, 'existing destination parent required' unless path.parent.directory?
  raise BootstrapError, 'canonical parent required' unless path.parent.realpath == path.parent
  parent = path.parent
  loop do
    info = parent.lstat
    unless info.directory? && [0, Process.uid].include?(info.uid)
      raise BootstrapError, 'unsafe ancestor owner or type'
    end
    if (info.mode & 0o022) != 0 && !(info.uid == 0 && (info.mode & 0o1000) != 0)
      raise BootstrapError, 'unsafe writable ancestor'
    end
    listing = IO.popen(['/bin/ls', '-lde', parent.to_s], err: File::NULL, unsetenv_others: true, &:read)
    raise BootstrapError, 'ancestor ACL inspection failed' unless $?.success?
    entries = listing.lines.drop(1).map(&:strip).reject(&:empty?)
    if entries.any? { |line| !/\bdeny\b/.match?(line) || /\ballow\b/.match?(line) }
      raise BootstrapError, 'ancestor allow or unknown ACL requires operator review'
    end
    break if parent.root?
    parent = parent.parent
  end
  path
end

def trusted_executable(value)
  path = Pathname.new(value).realpath
  info = path.stat
  unless Pathname.new(value).absolute? && info.file? && info.uid == 0 && (info.mode & 0o022).zero?
    raise BootstrapError, 'system-owned executable required'
  end
  path.ascend do |ancestor|
    entry = ancestor.stat
    unless entry.uid == 0 && (entry.mode & 0o022).zero?
      raise BootstrapError, 'system-owned executable ancestors required'
    end
  end
  path.to_s
end

def native(executable, *args)
  pid = Process.spawn(
    {'PATH' => '/usr/bin:/bin', 'LC_ALL' => 'C'}, executable, *args,
    in: File::NULL, out: File::NULL, err: File::NULL, unsetenv_others: true
  )
  begin
    status = Timeout.timeout(60) { Process.wait2(pid)[1] }
  rescue Timeout::Error
    Process.kill('KILL', pid) rescue nil
    Process.wait(pid) rescue nil
    raise BootstrapError, 'native helper timed out; incomplete private roots retained'
  end
  raise BootstrapError, 'native helper failed; incomplete private roots retained' unless status.success?
end

def crypto(*args)
  native('/usr/bin/openssl', *args)
end

def sync_directory(path)
  File.open(path, File::RDONLY) { |file| file.fsync }
end

def bootstrap(options)
  runtime_uid = options.fetch(:runtime_uid)
  if runtime_uid < 0 || [0, runtime_uid].include?(Process.uid) || Process.euid != Process.uid
    raise BootstrapError, 'separate non-root operator login required; runtime UID refused'
  end
  unless /\A[a-zA-Z0-9_.-]{1,80}\z/.match?(options.fetch(:operator_id))
    raise BootstrapError, 'bounded ASCII operator ID required'
  end
  trusted_executable('/usr/bin/ruby')
  trusted_executable('/usr/bin/openssl')
  trusted_executable('/bin/chmod')
  trusted_executable('/bin/ls')
  private_root = destination(options.fetch(:private_root))
  export_root = destination(options.fetch(:export_root))
  a, b = private_root.to_s, export_root.to_s
  if a == b || a.start_with?(b + '/') || b.start_with?(a + '/')
    raise BootstrapError, 'separate private and export destinations required'
  end
  unless private_root.parent.stat.uid == Process.uid
    raise BootstrapError, 'private parent must belong to operator'
  end
  old_mask = File.umask(0o077)
  begin
    # Existing roots are never opened, reset, deleted or chmodded. Errors leave
    # incomplete private evidence. No retry may overwrite a prior ceremony.
    Dir.mkdir(private_root, 0o700)
    Dir.mkdir(export_root, 0o700)
    receipts = private_root + 'retained-receipts'
    Dir.mkdir(receipts, 0o700)
    [private_root, export_root, receipts].each { |path| native('/bin/chmod', '-N', path.to_s) }
    key = private_root + 'operator-private.pem'
    public_key = export_root + 'operator-public.pem'
    crypto('genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:3072', '-out', key.to_s)
    info = key.lstat
    unless info.file? && info.nlink == 1 && info.uid == Process.uid && (info.mode & 0o777) == 0o600
      raise BootstrapError, 'unsafe generated private key; export incomplete'
    end
    crypto('pkey', '-in', key.to_s, '-pubout', '-out', public_key.to_s)
    crypto('pkey', '-pubin', '-in', public_key.to_s, '-noout')
    [key, public_key].each { |path| File.open(path, File::RDONLY) { |file| file.fsync } }
    File.chmod(0o644, public_key)
    manifest = {
      schema: 'isolated-paper-operator-bootstrap-v1', created_at_UTC: Time.now.utc.iso8601,
      operator_id: options.fetch(:operator_id), operator_uid: Process.uid, runtime_uid: runtime_uid,
      private_root: private_root.to_s, retained_receipts_root: receipts.to_s,
      public_export_root: export_root.to_s, public_verification_key_path: public_key.to_s,
      public_key_sha256: Digest::SHA256.file(public_key).hexdigest, key_algorithm: 'RSA-3072',
      ACLs_removed_on_new_roots: true,
      execution_allowed: false, grants_created: false, journal_heads_created: false,
      runtime_access_denial_verified: false, independent_retention_qualified: false
    }
    manifest_path = export_root + 'bootstrap.json'
    File.open(manifest_path, File::WRONLY | File::CREAT | File::EXCL, 0o600) do |file|
      file.write(JSON.pretty_generate(manifest) + "\n")
      file.flush
      file.fsync
    end
    File.chmod(0o644, manifest_path)
    [receipts, private_root, export_root].each { |path| sync_directory(path) }
    File.chmod(0o755, export_root)
    [private_root.parent, export_root.parent].each { |path| sync_directory(path) }
    manifest
  ensure
    File.umask(old_mask)
  end
end

if $PROGRAM_NAME == __FILE__
  begin
    options = {}
    parser = OptionParser.new do |opts|
      opts.banner = 'Isolated Mac operator bootstrap; no grants, heads or execution'
      opts.on('--runtime-uid UID', Integer) { |value| options[:runtime_uid] = value }
      opts.on('--operator-id ID') { |value| options[:operator_id] = value }
      opts.on('--private-root PATH') { |value| options[:private_root] = value }
      opts.on('--export-root PATH') { |value| options[:export_root] = value }
    end
    parser.parse!
    raise BootstrapError, 'unexpected arguments' unless ARGV.empty?
    puts JSON.generate(bootstrap(options))
  rescue BootstrapError, KeyError, SystemCallError, OptionParser::ParseError => error
    warn 'operator bootstrap blocked: ' + error.message
    exit 2
  end
end
