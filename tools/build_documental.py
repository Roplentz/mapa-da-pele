#!/usr/bin/env python3
"""Build independente do piloto documental, sem downloads e sem copiar o app de pesquisa."""
import argparse
from pathlib import Path
import shutil
ROOT = Path(__file__).resolve().parents[1]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="diretório novo, fora da pasta app")
    args = parser.parse_args()
    target = Path(args.output).resolve()
    if target.exists() or target == ROOT / "app" or (ROOT / "app") in target.parents:
        parser.error("use um diretório novo, separado da versão de pesquisa")
    target.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(ROOT / "pilot-documental" / "index.html", target / "index.html")
    print("Build documental: somente index.html; sem dependências ou modelos.")
if __name__ == "__main__":
    main()
