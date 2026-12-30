class Justopen < Formula
  desc "Type o and a few letters to open anything on your computer"
  homepage "https://justopen.dev/"
  url "https://github.com/bored-apes/justopen/releases/download/v1.3.0/justopen-1.3.0.tar.gz"
  version "1.3.0"
  sha256 "8e1b41fef4e785307ff124f44e59b4f096bbc35587416eb4615c6d675e94fdd6"
  license "MIT"

  uses_from_macos "python"
  uses_from_macos "zsh"

  def install
    libexec.install "bin", "lib", "shell", "plugins", "themes", "omz", "VERSION", "CHANGELOG.md"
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
