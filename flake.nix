{
  description = "r10n development environment (pure Blood v0.0.26)";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "aarch64-darwin" "x86_64-darwin" "aarch64-linux" "x86_64-linux" ];
      forAllSystems = function:
        nixpkgs.lib.genAttrs systems (system: function nixpkgs.legacyPackages.${system});
    in {
      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = with pkgs; [
            clang
            git
            just
            lefthook
            ffmpeg
            libwebp
            poppler_utils
            harfbuzz
            curl
            cacert
          ];

          shellHook = ''
            echo "r10n dev shell (pure Blood v0.0.26)"
            if command -v blood >/dev/null 2>&1; then
              echo "  blood   $(blood --version)"
            elif [ -x "$HOME/.blood/bin/blood" ]; then
              export PATH="$HOME/.blood/bin:$PATH"
              echo "  blood   $(blood --version)"
            else
              echo "  blood   not found — install with:"
              echo "          curl -fsSL https://blood-lang.org/install.sh | sh"
            fi
            echo "Entrypoints:"
            echo "  ./setup.sh setup   verify blood, fetch packages, install hooks"
            echo "  ./setup.sh check   version, check, test, lint, and docs build"
            echo "  ./setup.sh run     run r10n from source"
            echo "  ./setup.sh build   build, smoke-test, and package release tarball"
          '';
        };
      });

      formatter = forAllSystems (pkgs: pkgs.nixfmt-rfc-style);
    };
}
