# Boeing 707 model

Made for FlightGear by M. Kraus, Lake of Constance Hangar, copyright 2013. Licence: GPL version 3 or later, in `LICENSE`.
Taken from https://svn.code.sf.net/p/flightgear/fgaddon/trunk/Aircraft/707 on 29 December 2026. The untouched files are in `source/`.

Changes made here on 29 December 2026 by `convert.py`: wheels, doors for the wheels, cabin and cockpit fittings left out. Scaled to the published size of the 707-320 (46.6 m long, 43.4 m span). Lettering painted out of the texture. The result is `b707.json` and `b707.png`, under the same licence.

Run `uv run --no-project --with pillow --with numpy python render/models/b707/convert.py` to rebuild them.
