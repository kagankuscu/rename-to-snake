{
  description = "Obsidian dosya ismi standartlaştırıcı geliştirme ortamı";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs?ref=nixos-unstable";
  };

  outputs = { self, nixpkgs }: 
  let
    system = "x86_64-linux";
    pkgs = nixpkgs.legacyPackages.${system};

    rename-to-snake = pkgs.python3Packages.buildPythonApplication {
      pname = "rename-to-snake";
      version = "1.0";
      src = ./.;

      propagatedBuildInputs = [
        pkgs.python3Packages.typer
        pkgs.python3Packages.rich
      ];

      format = "other";
      installPhase = ''
        mkdir -p $out/bin
        cp rename_to_snake.py $out/bin/rename-to-snake
        chmod +x $out/bin/rename-to-snake
      '';
    };
  in
  {
    devShells.${system}.default = pkgs.mkShell {
      buildInputs = [ pkgs.python3 pkgs.uv ];
    };

    packages.${system}.default = rename-to-snake;
  };
}
