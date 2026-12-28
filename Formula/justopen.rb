class Justopen < Formula
  desc "Type o and a few letters to open anything on your Mac"
  homepage "https://bored-apes.github.io/justopen/"
  url "https://github.com/bored-apes/justopen/releases/download/v1.1.1/justopen-1.1.1.tar.gz"
  version "1.1.1"
  sha256 "5598c45c0c9e58ff9772a9c5cf3b851385bb2842355434e07ecb3ae545c106c7"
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
