"""Bodies poured in one piece, and what the two kits that make them share (nestkit, relickit): soft lumps run into one another, given as distances (Lump, box, capsule,
...), cut open, skinned as one and thinned out (casting, cowl, hull); the tones of their years; the small things people need; and the finish with the runs under
every lip.

A distance field is a function of points (an array, one a row) to how far each is from the skin, negative inside. What a kit has its own way comes as an argument:
lay (how the texture is laid on a skin: drape or another), casts (the materials that are poured).
"""
from kits.castkit.base import BALL, BELL, CORNER, DIRT, EYE, FILLET, LIP, RNG, TILE, UNDER, YEARS, Mould, reseed, rrect, _off, _round, _stone, _t  # noqa: F401
from kits.castkit.solids import ball, beads, box, capsule, drum, field, holes, Lump, on, opening, step, _join, _sections, _turn3, _waves  # noqa: F401
from kits.castkit.skin import casting, cowl, drape, hull, _marks, _poured, _tone  # noqa: F401
from kits.castkit.things import graft, helm, lamp, lever, seat, _sheet  # noqa: F401
from kits.castkit.output import CLEAN, SAND, export, finish, _runs  # noqa: F401
