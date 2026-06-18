from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


REEMPLAZOS: tuple[tuple[str, str], ...] = (
    (" == ", " != "),
    (" != ", " == "),
    (" > ", " <= "),
    (" < ", " >= "),
    (" >= ", " < "),
    (" <= ", " > "),
    (" True", " False"),
    (" False", " True"),
    (" and ", " or "),
    (" or ", " and "),
)


@dataclass(frozen=True)
class Mutante:
    Linea: int
    Original: str
    Mutado: str


def main() -> int:
    if len(sys.argv) < 2:
        print("uso: python3 Repositorio/Cache/tools/mutate.py src/archivo.py [--max N]", file=sys.stderr)
        return 2

    Ruta_Archivo: Path = Path(sys.argv[1])
    Maximo: int = _Leer_Maximo(sys.argv[2:])
    if not Ruta_Archivo.exists():
        print(f"archivo no existe: {Ruta_Archivo}", file=sys.stderr)
        return 2

    Carpeta_Repo: Path = Path.cwd()
    Carpeta_Cache: Path = Carpeta_Repo / "Repositorio" / "Cache" / f"mutacion_{Ruta_Archivo.stem}"
    Carpeta_Workspace: Path = Carpeta_Cache / "workspace"
    if Carpeta_Cache.exists():
        shutil.rmtree(Carpeta_Cache)
    shutil.copytree(
        Carpeta_Repo,
        Carpeta_Workspace,
        ignore=shutil.ignore_patterns(".git", "Repositorio", "__pycache__", "*.pyc"),
    )
    shutil.copytree(Carpeta_Repo / "Repositorio" / "Cache" / "tests", Carpeta_Workspace / "tests")

    Ruta_Mutada: Path = Carpeta_Workspace / Ruta_Archivo
    Lineas: list[str] = Ruta_Mutada.read_text(encoding="utf-8").splitlines()
    Mutantes: list[Mutante] = _Crear_Mutantes(Lineas)[:Maximo]
    Killed: int = 0
    Sobrevivientes: list[Mutante] = []

    for Mutante_Actual in Mutantes:
        Lineas_Mutadas: list[str] = Lineas.copy()
        Lineas_Mutadas[Mutante_Actual.Linea - 1] = Mutante_Actual.Mutado
        Ruta_Mutada.write_text("\n".join(Lineas_Mutadas) + "\n", encoding="utf-8")
        Resultado = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=Carpeta_Workspace,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if Resultado.returncode != 0:
            Killed += 1
        else:
            Sobrevivientes.append(Mutante_Actual)
        Ruta_Mutada.write_text("\n".join(Lineas) + "\n", encoding="utf-8")

    Total: int = len(Mutantes)
    Score: float = 100.0 if Total == 0 else (Killed / Total) * 100
    print(f"total: {Total}")
    print(f"killed: {Killed}")
    print(f"survived: {len(Sobrevivientes)}")
    print(f"score: {Score:.1f}%")
    for Mutante_Actual in Sobrevivientes[:10]:
        print(f"survived line {Mutante_Actual.Linea}: {Mutante_Actual.Original.strip()} -> {Mutante_Actual.Mutado.strip()}")
    return 0 if not Sobrevivientes else 1


def _Leer_Maximo(Argumentos: list[str]) -> int:
    if "--max" in Argumentos:
        Indice: int = Argumentos.index("--max")
        return int(Argumentos[Indice + 1])
    return 80


def _Crear_Mutantes(Lineas: list[str]) -> list[Mutante]:
    Mutantes: list[Mutante] = []
    for Numero, Linea in enumerate(Lineas, start=1):
        Texto: str = Linea.strip()
        if not Texto or Texto.startswith("#") or Texto.startswith("\"\"\""):
            continue
        for Original, Nuevo in REEMPLAZOS:
            if Original in Linea:
                Mutantes.append(Mutante(Numero, Linea, Linea.replace(Original, Nuevo, 1)))
                break
    return Mutantes


if __name__ == "__main__":
    raise SystemExit(main())

