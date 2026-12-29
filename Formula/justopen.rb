class Justopen < Formula
  desc "Type o and a few letters to open anything on your Mac"
  homepage "https://justopen.dev/"
  url "https://github.com/bored-apes/justopen/releases/download/v1.2.0/justopen-1.2.0.tar.gz"
  version "1.2.0"
  sha256 "7b07ccfde9960012cdd9497adf832cc4331bafd6d2045bea9e953f9dcaa18166"
  license "MIT"

  depends_on :macos

  def install
    libexec.install "bin", "lib", "shell", "plugins", "themes", "VERSION", "CHANGELOG.md"
    bin.install_symlink libexec/"bin/o"
    bin.install_symlink libexec/"bin/o" => "justopen"
  end

  def caveats
    <<~EOS
      One last step connects it to your terminal:
        o setup
    EOS
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/o version")
    assert_equal "84", shell_output("#{bin}/o calc '12*(3+4)'").strip
  end
end
