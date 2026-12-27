#!/usr/bin/env python3
"""Main cartuli package."""
import argparse
import logging
import os
import re
import sys

from carpeta import ProcessTracer, ImageHandler, trace_output
from pathlib import Path

from .definition import Definition
from .output import sheet_pdf_output


def parse_args(args: list[str] = None) -> argparse.Namespace:
    if args is None:
        args = sys.argv[1:]

    parser = argparse.ArgumentParser(description='Create a PDF with a list of images')
    parser.add_argument('definition_file', type=Path, default=Definition.DEFAULT_CARTULIFILE,
                        nargs='?', help='Cartulifile to be used')
    parser.add_argument('-c', '--cards', type=str, nargs='*', default=(),
                        help="Cards to include supporting shell patterns")
    parser.add_argument('-v', '--verbose', action='count', default=0,
                        help="Display verbose output")
    parser.add_argument('-T', '--trace-output', type=Path, default=None,
                        help="Output traces of image processing")
    return parser.parse_args(args)


def main(args=None):
    """Execute main package command line functionality."""
    args = parse_args()

    # Logging
    if args.verbose < 3:
        logging_format = '%(levelname)s - %(message)s'
    else:
        logging_format = '[%(asctime)s] %(levelname)s - %(name)s - %(message)s'
    logging.basicConfig(stream=sys.stderr, format=logging_format,
                        level=logging.WARN - args.verbose * 10)

    if args.verbose < 4:
        logging.getLogger('PIL').propagate = False
        logging.getLogger('cartuli.processing').propagate = False

    if not args.trace_output:
        _create_sheets(args)
        return 0

    tracer = ProcessTracer()
    processing_logger = logging.getLogger('cartuli.processing')
    previous_level = processing_logger.level
    processing_handler = ImageHandler(tracer.remote_tracer)
    processing_handler.setLevel(logging.DEBUG)
    processing_logger.setLevel(logging.DEBUG)
    processing_logger.addHandler(processing_handler)
    try:
        _create_sheets(args)
    finally:
        processing_logger.removeHandler(processing_handler)
        processing_logger.setLevel(previous_level)
        # Drain pending records before deciding whether there is output.
        tracer.wait_and_stop()

    if tracer:
        trace_output(tracer, args.trace_output)
    return 0


def _create_sheets(args):
    # Definition paths are relative to definition file
    logger = logging.getLogger('cartuli')
    definition_dir = Path(args.definition_file)
    if not definition_dir.is_dir():
        definition_dir = definition_dir.parent
    # TODO: Find a better way to manage definition relative paths
    os.chdir(definition_dir)

    files_filter = None
    if args.cards is not None:
        files_regex = re.compile(r'^.*(' + '|'.join(args.cards) + r').*$')
        files_filter = lambda x: not files_regex.match(x)   # noqa: E731

    definition = Definition.from_file(args.definition_file, files_filter=files_filter)
    logger.info(f"Loaded {args.definition_file} with {len(definition.decks)} decks")
    sheet_dir = definition_dir / 'sheets'
    for deck_names, sheet in definition.sheets.items():
        sheet_dir.mkdir(exist_ok=True)
        sheet_file = sheet_dir / f"{'_'.join(deck_names)}.pdf"
        logger.debug(f'Creating sheet {sheet_file}')
        sheet_pdf_output(sheet, sheet_file)


if __name__ == "__main__":
    sys.exit(main())
