"""Simula el despacho económico del Sistema Eléctrico Nacional de Chile."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import __version__
from .config import load_config


class _HelpFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        # argparse passes an empty prefix when building the subcommand name.
        super().add_usage(usage, actions, groups, "Uso: " if prefix is None else prefix)


def _options(parser: argparse.ArgumentParser, *, common: bool = False):
    options = parser.add_argument_group("Opciones")
    options.add_argument("-h", "--help", action="help", default=argparse.SUPPRESS,
                         help="Muestra esta ayuda y termina.")
    if common:
        options.add_argument("-c", "--config", type=Path, metavar="ARCHIVO",
                             help="Archivo YAML que modifica la configuración predeterminada.")
        options.add_argument("--data-dir", type=Path, default=Path("data"), metavar="DIR",
                             help="Directorio de datos originales y procesados (por defecto: %(default)s).")
        options.add_argument("--start", metavar="AAAA-MM-DD",
                             help="Primer día del período. Reemplaza la fecha configurada.")
        options.add_argument("--end", metavar="AAAA-MM-DD",
                             help="Último día del período. Reemplaza la fecha configurada.")
    return options


def _load(args) -> dict:
    cfg = load_config(args.config)
    if args.start:
        cfg["period"]["start"] = args.start
    if args.end:
        cfg["period"]["end"] = args.end
    return cfg


def main(argv: list[str] | None = None) -> int:
    settings = {"add_help": False, "formatter_class": _HelpFormatter}
    parser = argparse.ArgumentParser(prog="pypsa-chile", description=__doc__, **settings)
    options = _options(parser)
    options.add_argument("--version", action="version", version=f"%(prog)s {__version__}",
                         help="Muestra la versión del programa y termina.")
    options.add_argument("-v", "--verbose", action="store_true",
                         help="Muestra información detallada durante la ejecución.")
    sub = parser.add_subparsers(title="Comandos", dest="command", required=True)

    def command(name: str, description: str) -> argparse.ArgumentParser:
        return sub.add_parser(name, help=description, description=description, **settings)

    p_fetch = command("fetch", "Descarga y procesa los datos del CEN para el período indicado.")
    fetch_options = _options(p_fetch, common=True)
    fetch_options.add_argument("--force", action="store_true",
                               help="Vuelve a descargar y procesar los datos aunque ya existan.")

    p_run = command("run", "Construye la red, optimiza el despacho y lo compara con la generación observada.")
    run_options = _options(p_run, common=True)
    run_options.add_argument("-o", "--out", type=Path, default=Path("results"), metavar="DIR",
                             help="Directorio de resultados (por defecto: %(default)s).")
    run_options.add_argument("--report", action="store_true", help="Genera también el informe HTML.")

    p_rep = command("report", "Genera un informe HTML a partir de los resultados.")
    inputs = p_rep.add_argument_group("Argumentos")
    inputs.add_argument("results", type=Path, nargs="?", default=Path("results"), metavar="DIR",
                        help="Directorio de resultados (por defecto: %(default)s).")
    report_options = _options(p_rep)
    report_options.add_argument("-o", "--out", type=Path, metavar="ARCHIVO",
                                help="Ruta del informe HTML (por defecto: report.html en el "
                                     "directorio de resultados).")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")
    if not args.verbose:
        logging.getLogger("pypsa_chile").setLevel(logging.INFO)

    if args.command == "fetch":
        from .fetch import fetch

        for path in fetch(_load(args), args.data_dir, force=args.force):
            print(path)
    elif args.command == "run":
        from .run import run

        summary = run(_load(args), args.data_dir, args.out)
        print(f"results written to {args.out}")
        print(f"demand {summary['demand_gwh']:,.1f} GWh, unserved {summary['load_shedding_gwh']:,.2f} GWh")
        if args.report:
            from .report import build_report

            print(build_report(args.out))
    elif args.command == "report":
        from .report import build_report

        print(build_report(args.results, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
