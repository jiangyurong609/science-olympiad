# Rocks and Minerals specimen-image audit (2027 National List)

Scope: the 150 specimens named in `division_b_scope.json` (`named_entities`, minus the two non-specimen
rows "Bowen's Reaction Series" and "2027 National Rocks and Minerals List"). Images live in
`app/static/media/rocks-and-minerals/`, described in `app/static/media/manifest.json` (key
`rocks-and-minerals`), and since this change are tracked in git (`.gitignore` exception; guarded by
`tests/test_specimen_images.py`).

"Own" means the photo is of that specimen, not of a different variety. Every photo was viewed.

## Counts

| | before | after |
|---|---|---|
| Own, clean photo | 133 | 150 |
| Own but defective (montage / thin section) | 3 | 0 |
| Stand-in for a different variety | 3 | 0 |
| No image | 11 | 0 |

Before: missing = Feldspar Group, Plagioclase feldspars, Satin Spar, Milky Quartz, Rock Crystal,
Tuff Breccia, Lignite, Fossil Limestone, Quartz Sandstone, Garnet Schist, Mica Schist. Stand-ins =
Kunzite (reused Spodumene's file), Rock Salt (matched Halite's crystal), Alabaster (a carved Egyptian
calcite-alabaster jar, the wrong material). Defective = Calcite and Potassium feldspars (4-panel
montages), Greywacke (thin-section montage).

17 photographs were added or replaced (all Wikimedia Commons, downscaled to max 1000 px JPEG q80). The
other 136 library files were also downscaled to the same bound (library 36 MB to about 17 MB) so the
tracked set stays small. Manifest rows for new photos additionally carry `title`, `license_url` and
`file_url`.

## Remaining gaps (weak, not missing)

Own and correctly named, but not an ideal hand specimen on a plain background. A real station
would normally show a hand sample, so these are worth upgrading if a better open photo turns up:
Chalk (sea cliff), Limestone (karst landscape), Travertine (terraces), Marble, Shale, Slate,
Banded Iron Formation, Dolostone, Amphibolite (outcrops/boulders), Tuff Breccia (outcrop close-up;
no open hand-sample photo was found), Rhyolite (polished porphyry slab), Sapphire (cut stone in
jewelry), Beryl (museum display). Group rows (Apatite, Garnet, Amphibole, Mica, Pyroxene, Feldspar,
Plagioclase) use one representative member; Orthoclase/Microcline uses the orthoclase photo
(`microcline-feldspar.jpg` also exists). Gem-variety photos such as Citrine, Sapphire and Kunzite
are of rough or cut stones, which is how the list presents them.

## Licence mix (150 images)

CC BY-SA (share-alike, any version): 106. CC BY: 26. CC0: 8. Public domain: 10 (Pyrolusite, Beryl,
Labradorite, Wollastonite, Sapphire, Oolitic Limestone, Bituminous coal, Sandstone, Chert, Lignite).
Breakdown: CC BY-SA 3.0 57, CC BY-SA 4.0 38, CC BY 2.0 21, CC BY-SA 2.5 4, CC BY 3.0 3, CC BY-SA 3.0
de 2, CC BY-SA 2.0 2, CC BY 4.0 2, and one each of CC BY-SA 2.0 br, 3.0 nl, 1.0. No NC or ND images.
Obligations: every CC BY / BY-SA image needs visible author + licence credit wherever it is shown
(the manifest `attribution`, `license`, `source_url` fields carry it). Share-alike applies to
adaptations of the image itself (the downscaling counts); it does not extend to the surrounding
exam text. Nine of the new photos are by James St. John (CC BY 2.0), credited by name.

## Table

| Specimen | Image file | Licence | Before | After |
|---|---|---|---|---|
| Ulexite | `ulexite.jpg` | CC BY-SA 3.0 | own | own |
| Aragonite | `aragonite.jpg` | CC BY-SA 4.0 | own | own |
| Azurite | `azurite.jpg` | CC BY-SA 4.0 | own | own |
| Calcite | `calcite.jpg` | CC BY 2.0 | defective (4-panel montage incl. cave formations) | own |
| Dolomite | `dolomite.jpg` | CC BY-SA 3.0 | own | own |
| Malachite | `malachite.jpg` | CC BY-SA 3.0 | own | own |
| Magnesite | `magnesite.jpg` | CC BY-SA 3.0 | own | own |
| Rhodochrosite | `rhodochrosite.jpg` | CC BY-SA 4.0 | own | own |
| Siderite | `siderite.jpg` | CC BY-SA 4.0 | own | own |
| Copper | `copper.jpg` | CC BY-SA 3.0 | own | own |
| Diamond | `diamond.jpg` | CC0 | own | own |
| Gold | `gold.jpg` | CC BY-SA 3.0 de | own | own |
| Graphite | `graphite.jpg` | CC BY-SA 3.0 | own | own |
| Silver | `silver.jpg` | CC BY-SA 3.0 de | own | own |
| Sulfur | `sulfur.jpg` | CC BY-SA 4.0 | own | own |
| Fluorite | `fluorite.jpg` | CC BY-SA 3.0 | own | own |
| Halite | `halite.jpg` | CC BY-SA 4.0 | own | own |
| Corundum | `corundum.jpg` | CC BY-SA 3.0 | own | own |
| Goethite/Limonite | `goethite-limonite.jpg` | CC BY-SA 3.0 | own | own |
| Hematite | `hematite.jpg` | CC BY-SA 2.5 | own | own |
| Magnetite | `magnetite.jpg` | CC BY-SA 3.0 | own | own |
| Pyrolusite | `pyrolusite.jpg` | Public domain | own | own |
| Rutile | `rutile.jpg` | CC BY-SA 3.0 | own | own |
| Zincite | `zincite.jpg` | CC BY-SA 2.0 | own | own |
| Turquoise | `turquoise.jpg` | CC BY-SA 3.0 | own | own |
| Apatite Group | `apatite.jpg` | CC BY 2.0 | own | own |
| Fluorapatite | `fluorapatite.jpg` | CC BY-SA 3.0 | own | own |
| Pyromorphite | `pyromorphite.jpg` | CC BY-SA 4.0 | own | own |
| Vanadinite | `vanadinite.jpg` | CC BY-SA 4.0 | own | own |
| Barite | `barite.jpg` | CC BY-SA 4.0 | own | own |
| Celestite/Celestine | `celestite-celestine.jpg` | CC BY-SA 4.0 | own | own |
| Gypsum | `gypsum.jpg` | CC BY-SA 4.0 | own | own |
| Alabaster (massive gypsum) | `alabaster-massive-gypsum.jpg` | CC BY-SA 3.0 | stand-in (carved Egyptian calcite-alabaster jar, wrong material) | own |
| Satin Spar (fibrous gypsum) | `satin-spar-fibrous-gypsum.jpg` | CC BY 2.0 | missing | own |
| Selenite (crystalline gypsum) | `selenite-crystalline-gypsum.jpg` | CC BY-SA 3.0 | own | own |
| Bornite | `bornite.jpg` | CC BY-SA 3.0 | own | own |
| Chalcopyrite | `chalcopyrite.jpg` | CC BY-SA 3.0 | own | own |
| Galena | `galena.jpg` | CC BY-SA 4.0 | own | own |
| Pyrite | `pyrite.jpg` | CC BY-SA 4.0 | own | own |
| Sphalerite | `sphalerite.jpg` | CC BY-SA 4.0 | own | own |
| Stibnite | `stibnite.jpg` | CC BY-SA 3.0 | own | own |
| Amphibole Group | `amphibole-group.jpg` | CC BY-SA 3.0 | own | own |
| Actinolite | `actinolite.jpg` | CC BY-SA 4.0 | own | own |
| Hornblende | `hornblende.jpg` | CC BY-SA 3.0 | own | own |
| Tremolite | `tremolite.jpg` | CC BY-SA 4.0 | own | own |
| Apophyllite | `apophyllite.jpg` | CC BY-SA 3.0 | own | own |
| Beryl | `beryl.jpg` | Public domain | own | own (weak: museum display of 3 crystals) |
| Chrysocolla | `chrysocolla.jpg` | CC BY-SA 3.0 | own | own |
| Dioptase | `dioptase.jpg` | CC BY-SA 4.0 | own | own |
| Epidote | `epidote.jpg` | CC BY 4.0 | own | own |
| Feldspar Group | `feldspar-group.jpg` | CC0 | missing | own |
| Plagioclase feldspars | `plagioclase-feldspars.jpg` | CC BY-SA 3.0 | missing | own |
| Albite | `albite.jpg` | CC BY 3.0 | own | own |
| Labradorite | `labradorite.jpg` | Public domain | own | own |
| Potassium feldspars | `potassium-feldspars.jpg` | CC BY 2.0 | defective (4-panel montage) | own |
| Amazonite | `amazonite.jpg` | CC BY-SA 2.0 br | own | own |
| Orthoclase/Microcline | `orthoclase-feldspar.jpg` | CC BY-SA 4.0 | own | own |
| Garnet Group | `garnet.jpg` | CC BY-SA 3.0 | own | own |
| Almandine | `almandine-garnet.jpg` | CC BY-SA 4.0 | own | own |
| Grossular | `grossular.jpg` | CC BY-SA 3.0 | own | own |
| Kaolinite | `kaolinite.jpg` | CC BY 2.0 | own | own |
| Kyanite | `kyanite.jpg` | CC BY-SA 3.0 | own | own |
| Mica Group | `mica-group.jpg` | CC BY-SA 2.0 | own | own |
| Biotite | `biotite.jpg` | CC BY-SA 3.0 nl | own | own |
| Lepidolite | `lepidolite.jpg` | CC BY-SA 3.0 | own | own |
| Muscovite | `muscovite-mica.jpg` | CC BY-SA 3.0 | own | own |
| Olivine | `olivine.jpg` | CC BY-SA 3.0 | own | own |
| Prehnite | `prehnite.jpg` | CC BY-SA 4.0 | own | own |
| Pyroxene Group | `pyroxene-group.jpg` | CC BY-SA 3.0 | own | own |
| Augite | `augite.jpg` | CC BY-SA 4.0 | own | own |
| Rhodonite | `rhodonite.jpg` | CC BY-SA 4.0 | own | own |
| Spodumene | `spodumene.jpg` | CC BY-SA 3.0 | own | own |
| Quartz | `quartz.jpg` | CC BY-SA 4.0 | own | own |
| Aventurine | `aventurine.jpg` | CC BY-SA 3.0 | own | own |
| Agate/Chalcedony | `agate-chalcedony.jpg` | CC BY-SA 3.0 | own | own |
| Amethyst | `amethyst.jpg` | CC BY-SA 4.0 | own | own |
| Citrine | `citrine.jpg` | CC BY-SA 4.0 | own | own |
| Jasper | `jasper.jpg` | CC BY 2.0 | own | own |
| Milky Quartz | `milky-quartz.jpg` | CC BY 2.0 | missing | own |
| Opal | `opal.jpg` | CC BY-SA 3.0 | own | own |
| Rock Crystal | `rock-crystal.jpg` | CC0 | missing | own |
| Rose Quartz | `rose-quartz.jpg` | CC BY 2.0 | own | own |
| Smoky Quartz | `smoky-quartz.jpg` | CC BY 3.0 | own | own |
| Tiger's Eye | `tiger-s-eye.jpg` | CC BY-SA 4.0 | own | own |
| Sodalite | `sodalite.jpg` | CC BY-SA 3.0 | own | own |
| Staurolite | `staurolite.jpg` | CC BY-SA 3.0 | own | own |
| Stilbite | `stilbite.jpg` | CC BY-SA 3.0 | own | own |
| Talc | `talc.jpg` | CC BY-SA 3.0 | own | own |
| Topaz | `topaz.jpg` | CC BY-SA 3.0 | own | own |
| Tourmaline | `tourmaline.jpg` | CC BY-SA 3.0 | own | own |
| Willemite | `willemite.jpg` | CC BY-SA 3.0 | own | own |
| Wollastonite | `wollastonite.jpg` | Public domain | own | own |
| Zircon | `zircon.jpg` | CC BY-SA 3.0 | own | own |
| Emerald (beryl) | `emerald-beryl.jpg` | CC0 | own | own |
| Aquamarine (beryl) | `aquamarine-beryl.jpg` | CC BY-SA 2.5 | own | own |
| Morganite (beryl) | `morganite-beryl.jpg` | CC BY-SA 3.0 | own | own |
| Kunzite (spodumene) | `kunzite-spodumene.jpg` | CC BY-SA 3.0 | stand-in (same file as Spodumene) | own |
| Hiddenite (spodumene) | `hiddenite-spodumene.jpg` | CC BY-SA 3.0 | own | own |
| Peridot (olivine) | `peridot-olivine.jpg` | CC BY-SA 3.0 | own | own |
| Ruby (corundum) | `ruby-corundum.jpg` | CC BY-SA 3.0 | own | own |
| Sapphire (corundum) | `sapphire-corundum.jpg` | Public domain | own | own (weak: cut stone in jewelry) |
| Pearl | `pearl.jpg` | CC BY-SA 3.0 | own | own |
| Amber | `amber.jpg` | CC BY-SA 4.0 | own | own |
| Andesite | `andesite-igneous.jpg` | CC BY-SA 3.0 | own | own |
| Basalt | `basalt-igneous.jpg` | CC BY 2.0 | own | own |
| Diorite | `diorite-igneous.jpg` | CC BY-SA 3.0 | own | own |
| Gabbro | `gabbro-igneous.jpg` | CC0 | own | own |
| Granite | `granite-igneous.jpg` | CC BY-SA 4.0 | own | own |
| Obsidian | `obsidian-igneous.jpg` | CC BY-SA 3.0 | own | own |
| Pegmatite | `pegmatite.jpg` | CC BY-SA 2.5 | own | own |
| Peridotite | `peridotite.jpg` | CC0 | own | own |
| Pumice | `pumice-igneous.jpg` | CC BY-SA 3.0 | own | own |
| Rhyolite | `rhyolite-igneous.jpg` | CC BY-SA 3.0 | own | own (weak: polished porphyry slab) |
| Scoria | `scoria.jpg` | CC0 | own | own |
| Syenite | `syenite.jpg` | CC BY 2.0 | own | own |
| Tuff | `tuff.jpg` | CC BY-SA 4.0 | own | own |
| Tuff Breccia | `tuff-breccia.jpg` | CC BY-SA 4.0 | missing | own (weak: outcrop close-up (no hand specimen found)) |
| Banded Iron Formation | `banded-iron-formation.jpg` | CC BY 2.0 | own | own (weak: outcrop) |
| Bauxite | `bauxite.jpg` | CC BY-SA 1.0 | own | own |
| Breccia | `breccia-sedimentary.jpg` | CC BY-SA 3.0 | own | own |
| Chert/Flint | `chert-sedimentary.jpg` | Public domain | own | own |
| Conglomerate | `conglomerate-sedimentary.jpg` | CC BY 2.0 | own | own |
| Diatomite | `diatomite.jpg` | CC BY 2.0 | own | own |
| Dolostone | `dolostone.jpg` | CC BY 3.0 | own | own (weak: outcrop) |
| Rock Salt (Halite) | `rock-salt-halite.jpg` | CC BY 2.0 | stand-in (matched Halite's crystal photo; no own entry) | own |
| Rock Gypsum | `rock-gypsum-sedimentary.jpg` | CC BY 2.0 | own | own |
| Shale | `shale-sedimentary.jpg` | CC BY-SA 4.0 | own | own (weak: outcrop) |
| Anthracite | `anthracite.jpg` | CC BY-SA 4.0 | own | own |
| Bituminous coal | `bituminous-coal.jpg` | Public domain | own | own |
| Lignite | `lignite.jpg` | Public domain | missing | own |
| Limestone | `limestone-sedimentary.jpg` | CC BY-SA 4.0 | own | own (weak: karst landscape) |
| Chalk | `chalk.jpg` | CC BY-SA 4.0 | own | own (weak: sea-cliff landscape) |
| Coquina | `coquina.jpg` | CC BY 4.0 | own | own |
| Fossil Limestone | `fossil-limestone.jpg` | CC BY 2.0 | missing | own |
| Oolitic Limestone | `oolitic-limestone.jpg` | Public domain | own | own |
| Travertine | `travertine.jpg` | CC BY-SA 4.0 | own | own (weak: terrace landscape) |
| Sandstone | `sandstone-sedimentary.jpg` | Public domain | own | own |
| Arkose | `arkose.jpg` | CC BY 2.0 | own | own |
| Greywacke | `greywacke.jpg` | CC0 | defective (thin-section montage, not a hand specimen) | own |
| Quartz Sandstone | `quartz-sandstone.jpg` | CC BY 2.0 | missing | own |
| Amphibolite | `amphibolite.jpg` | CC BY-SA 3.0 | own | own (weak: boulder outcrop) |
| Gneiss | `gneiss-metamorphic.jpg` | CC BY-SA 3.0 | own | own |
| Marble | `marble-metamorphic.jpg` | CC BY-SA 2.5 | own | own (weak: weathered outcrop) |
| Phyllite | `phyllite-metamorphic.jpg` | CC BY-SA 4.0 | own | own |
| Quartzite | `quartzite-metamorphic.jpg` | CC BY-SA 4.0 | own | own |
| Garnet Schist | `garnet-schist.jpg` | CC BY 2.0 | missing | own |
| Mica Schist | `mica-schist.jpg` | CC BY 2.0 | missing | own |
| Talc Schist (Soapstone) | `talc-schist-soapstone.jpg` | CC BY-SA 3.0 | own | own |
| Serpentinite | `serpentinite.jpg` | CC BY-SA 4.0 | own | own |
| Slate | `slate-metamorphic.jpg` | CC BY 2.0 | own | own (weak: outcrop) |
