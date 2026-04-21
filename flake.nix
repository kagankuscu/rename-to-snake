{
  description = "Obsidian dosya ismi standartlaştırıcı geliştirme ortamı";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs?ref=nixos-unstable";
  };

  outputs = { self, nixpkgs }: 
  let
    system = "x86_64-linux";
    pkgs = nixpkgs.legacyPackages.${system};
  in
  {
    devShells.${system}.default = pkgs.mkShell {
      buildInputs = [
        pkgs.python311
        pkgs.uv
        pkgs.pyright
      ];

      shellHook = ''
        echo "🌿 Obsidian Düzenleyici Ortamı Hazır!"
        echo "Python: $(python --version)"

        if [ ! -d ".venv" ]; then
          echo "Sanal ortam oluşturuluyor..."
          uv venv
        fi

        # source .venv/bin/activate

        if [ -f "pyproject.toml" ]; then
          uv pip install -e .
        elif [ -f "requirement.txt" ]; then
          uv pip intall -r requirements.txt
        fi
      '';
    };
  };
}
