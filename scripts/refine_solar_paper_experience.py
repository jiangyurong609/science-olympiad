"""Repair retained whole-paper critique; never writes approval or production data."""
from scripts.curate_solar_papers import brief


def refine(by_old, variant):
    # Four previously redundant three-part calculations become focused answers.
    # Preserve all twenty math tasks while allowing more time for synthesis.
    if variant == 1:
        by_old[11]['stem']='An idealized Venus-like planet receives Venus’s solar flux and has the same Bond albedo. Its atmosphere is transparent to incoming sunlight and outgoing infrared; absorbed sunlight heats a uniformly redistributed surface. Neglect internal heating and other vertical energy transfers. Compared with present Venus, which result is most justified?'
        by_old[15]['stem']=by_old[15]['stem'].replace('finds a seasonal dark streak','finds a dark streak that repeatedly elongates downslope during one season')
        by_old[16]['stem']=by_old[16]['stem'].replace('A hypothetical magnetic survey','A hypothetical Galileo-inspired magnetic survey')
        choice(by_old[13], 'Two hypothetical VERITAS-style radar views of Venus show a new bright patch, but incidence angle and instrument gain differ. Which next comparison best tests actual surface change rather than viewing or calibration effects?',
            'Repeat calibrated radar mapping at matched geometry and compare independent topographic or emissivity evidence.',
            ['Compare uncalibrated image brightness after independently stretching both displays.', 'Compare a single DAVINCI atmospheric profile with the radar brightness and assume their spatial scales match.', 'Compare cloud-top visible images at the two dates without modeling their connection to the surface.'],
            'Matched calibration and geometry control two stated alternatives; independent surface-sensitive information can strengthen a geological-change interpretation. Atmospheric or cloud data alone do not directly resolve the radar-return ambiguity.')
        by_old[21]['stem']='A Venus Express-inspired remote spectrum suggests an unusual surface emissivity in a cloud-covered region. A proposed VERITAS follow-up must compare regional elevation and radar-scattering structure over hundreds of kilometers. Which plan supplies these complementary data?'
        by_old[23]['stem']='Researchers compare water-related geology at Jezero Crater and a widely separated Martian site. Only the Jezero target lies within Perseverance’s reachable operating area. They need regional context at both sites and a local core at Jezero. Which plan best balances coverage and local detail?'
        brief(by_old[35], 'Two modeled blackbodies have thermal-spectrum peaks at 900 nm and 300 nm. Give T_300/T_900 as an exact number.', '3', 'Gives the requested ratio 3; no working is required.', ('3:1',))
        brief(by_old[39], 'World A has mass 9M and radius 4R; B has mass M and radius R. Ignoring rotation, atmosphere and losses, give v_escape,A/v_escape,B as an exact fraction.', '3/2', 'Gives the requested escape-speed ratio 3/2; no working is required.', ('1.5',))
        brief(by_old[43], 'A sealed model follows N₂O₄(g) ⇌ 2NO₂(g), with Q = [NO₂]²/[N₂O₄] and K = 1/2. Initially both concentrations equal 2 in consistent units. State the net reaction direction toward equilibrium.', 'Toward N₂O₄, or to the left.', 'States the net reverse direction, toward N₂O₄, consuming NO₂; no working is required.', ('Left', 'Reverse', 'Toward reactants'))
        brief(by_old[45], 'A model reaction follows ln k = (−Ea/R)(1/T) + ln A. A graph of ln k against 1/T has slope m. Give Ea in terms of m and R.', '−mR', 'Gives Ea=−mR or an algebraically equivalent expression; no working is required.', ('-m*R', '-mR'))
        # The earlier item does not demonstrate post-exposure viability.
        i=by_old[10]
        i['choices']=[c.replace('Y shows stress survival without evidence of active growth', 'Y is dormant with no evidence of active growth') for c in i['choices']]
        i['answer']=i['answer'].replace('Y shows stress survival without evidence of active growth', 'Y is dormant with no evidence of active growth')
        i['explanation']=i['explanation'].replace('Y shows stress survival', 'Y shows dormancy, which alone does not demonstrate post-exposure viability')
        # Distinct synthesis tasks use new observations, rather than restating
        # the magnetic, chemical and detection conclusions in concept items.
        written(by_old[52],
            'A synthetic plume-sampling experiment inspired by Cassini measures a candidate organic compound: plume-on signal 12 units, plume-off signal 4 units, and onboard blank 3 units, all normalized equally. Give three concise components: (1) the plume-on minus plume-off excess, (2) one controlled repeat that tests whether the excess is plume-related, and (3) why an excess alone cannot distinguish abiotic synthesis from biology.',
            'The excess is 8 units. Repeat matched plume-on/off sampling while controlling instrument settings and tracking blanks or plume density; a plume-correlated reproducible excess strengthens source attribution. Both abiotic and biological chemistry can produce organics, so a signal excess alone does not establish its production mechanism.',
            ['Calculates the plume-on minus plume-off excess as 8 units.', 'Proposes a controlled repeat with matched sampling/instrument conditions and backgrounds or a test of correlation with plume density.', 'Explains that organic production can be abiotic or biological, so source attribution is not a unique mechanism or life detection.'])
        written(by_old[53],
            'A synthetic Bennu sample study reports compound X at 20 units in subsample A and below a detection limit of 2 units in B; equal-mass blanks are below 1 unit. Give three concise components: (1) the bound on the abundance ratio A/B if B is positive, (2) one sampling design that tests whether this difference reflects mineral-scale heterogeneity, and (3) why one nondetection cannot establish that all of Bennu lacks X.',
            'For positive B below 2 units, A/B is greater than 10; if B is zero the ratio is undefined. Analyze independently handled, mapped subsamples from multiple mineral contexts with matched blanks and detection limits. B is only one sample and a nondetection is an upper bound, not proof of zero throughout a heterogeneous asteroid.',
            ['Gives A/B>10 for positive B<2; accepts the qualification that a ratio with zero B is undefined.', 'Proposes independent mapped subsampling across mineral contexts with matched analytical controls.', 'Distinguishes a detection-limit upper bound in one subsample from a whole-asteroid absence claim.'])
        written(by_old[54],
            'A hypothetical Europa ice-sounding radar records a deep echo on one flyby but no echo on a second, with different viewing geometry and higher radio noise. Give three concise components: (1) a non-geological reason for the nondetection, (2) a controlled repeat observation to distinguish geometry/noise effects from a persistent subsurface boundary, and (3) one mission resource cost of obtaining that repeat. A missing echo does not by itself establish dry ice.',
            'Greater noise or unfavorable incidence can hide a real echo; attenuation or surface clutter is also possible. Repeat a matched ground track/geometry with comparable noise and radar settings, or combine repeated geometries with a quantified detectability model. Extra flybys require time, radiation margin, propellant for trajectory changes or downlink capacity.',
            ['Identifies a plausible instrumental, geometric, clutter or attenuation explanation for the missing echo.', 'Proposes a repeat with controlled geometry/noise/settings or an explicit detectability comparison across repeated tracks.', 'Names a realistic cost such as mission time, radiation exposure, trajectory propellant or data/downlink capacity.'])
        written(by_old[55],
            'TRAPPIST-1 and LHS 1140 have cool red-dwarf hosts; Kepler-452 has a Sun-like G2 host. For an idealized comparison, take host luminosities as 1/100, 1/25 and 1 solar luminosity respectively, and use equal received flux with F proportional to L/d². Give three concise components: (1) TRAPPIST-1-like and LHS-1140-like orbital distances relative to the G2 distance, (2) one atmospheric-retention or irradiation factor beyond equal bolometric flux, and (3) one observation needed before inferring surface liquid water. These model luminosities are invented, not measurements of the named stars.',
            'The distance ratios are 1/10 and 1/5. Stellar high-energy radiation/activity, atmospheric escape, composition, pressure or magnetic/particle environment can differ despite equal bolometric flux. Constrain atmospheric composition/pressure and temperature, albedo or water-related spectral evidence with model limits; equal flux alone does not establish liquid surface water.',
            ['Uses the square-root luminosity relation to give both distance ratios 1/10 and 1/5 in the stated order; correct setup can earn this component despite later arithmetic error.', 'Identifies a justified irradiation/retention or atmospheric factor beyond equal bolometric flux.', 'Proposes a relevant atmospheric, temperature, albedo or water-sensitive observation and connects it to testing surface liquid-water conditions.'])
        # Focus two synthesis responses; preserve genuine extended reasoning in
        # the other eight rather than requiring ten consecutive mini-essays.
        i=by_old[51]
        written(i,
            'A hypothetical Perseverance traverse records branching channels that widen downhill, with no liquid present today. Give two concise components: (1) compare past flowing water with one plausible alternative using the observed geometry, and (2) name a rover observation or sample analysis, with an expected result, that would distinguish the proposed mechanisms.',
            'Branching downhill channels are consistent with past flowing water; mass wasting or another erosional process needs consideration rather than a unique water claim. Grain sorting, sedimentary fabrics, aqueous alteration minerals or channel cross-sections could test the alternatives; explain which observed result favors the proposed mechanism.',
            ['Links the downhill branching geometry to past flow while comparing one plausible alternative without claiming uniquely proven water.', 'Proposes a discriminating observation or analysis and a result that would favor one of the compared processes.'])
        i['points']=2;i['estimated_seconds']=50
        i=by_old[55]
        written(i,
            'TRAPPIST-1 and LHS 1140 have cool red-dwarf hosts; Kepler-452 has a Sun-like G2 host. For an idealized comparison, take invented host luminosities of 1/100, 1/25 and 1 solar luminosity, respectively. Use equal received flux with F proportional to L/d². Give two concise components: (1) the first two orbital distances divided by the G2 distance, and (2) one atmosphere-sensitive observation needed before inferring surface liquid water, explaining the uncertainty it addresses.',
            'The distance ratios are 1/10 and 1/5. Atmospheric spectra can constrain composition and greenhouse effects, but clouds or degeneracy must be modeled; pressure/temperature constraints or other justified atmosphere-sensitive observations can also test whether surface liquid water is possible. Equal bolometric flux alone does not establish a habitable surface.',
            ['Uses the square-root luminosity relation to give 1/10 and 1/5 in the stated order; correct setup can earn this component despite later arithmetic error.', 'Proposes a relevant atmospheric composition, pressure or temperature observation and explains the corresponding uncertainty in surface liquid-water conditions.'])
        i['points']=2;i['estimated_seconds']=50
        # Name the actual Clipper radar instead of leaving this permitted
        # mission's coverage implicit; JUICE remains assessed elsewhere.
        brief(by_old[26], 'Europa Clipper’s REASON instrument sends radio waves and receives echoes to investigate ice structure. Name the instrument class.', 'Ice-penetrating radar', 'Identifies ice-penetrating radar or radar sounding.', ('Radar sounding','Radar'))
        by_old[26]['science_sources'].append('https://science.nasa.gov/mission/europa-clipper/')
        choice(by_old[61], 'Examine the attached Mars outcrop image. Which history is most consistent with its bed geometry and exposed margins?',
            'Layered material accumulated and was subsequently exposed and eroded.',
            ['Compression folded a formerly flat sequence into tightly repeated curved limbs.', 'An impact excavated an unstratified block surrounded by radial ejecta rays.', 'A single thick lava unit developed vertical cooling columns without sedimentary bedding.'],
            'The visible subhorizontal beds and eroded outcrop margins support accumulation followed by exposure and erosion; the image alone does not uniquely identify depositional medium or dates.')
        choice(by_old[62], 'For the attached layered Mars outcrop, which follow-up most directly distinguishes deposition by flowing water from volcanic emplacement?',
            'Acquire scaled close-ups of grain sorting, sedimentary structures and mineral textures across the beds.',
            ['Measure only atmospheric methane above the outcrop.', 'Repeat the panorama with a different color stretch but the same spatial resolution.', 'Measure only present surface temperature at midday.'],
            'Grain-scale sedimentary structures, sorting and textures test depositional mechanisms. Color stretching, current air chemistry or one temperature do not directly resolve the bed-forming process.')
        choice(by_old[66], 'Use the geometry of the narrow, intersecting traces in the attached Europa image. Which is the best working interpretation, pending higher-resolution mapping?',
            'Fracturing or tectonic deformation of the ice, with the driving stress still uncertain.',
            ['Radial impact rays from one central crater.', 'Parallel wind-built dune ridges migrated across a loose surface.', 'Branching surface rivers cut valleys that converge downhill.'],
            'Long intersecting lineaments are consistent with ice deformation. Their geometry is unlike a single radial ejecta pattern, parallel dune field or branching drainage network; the image does not establish the stress source or an ocean by itself.')
        choice(by_old[72], 'Inspect the bright material beyond Enceladus’s limb in the attached image. Which source geometry best explains its visible structure?',
            'Several localized sources rather than uniform emission over the entire surface.',
            ['A globally uniform atmosphere with a single smooth limb-brightening envelope.', 'An equatorial ring seen edge-on as a straight band through the disk.', 'Sunlit mountain peaks entirely within the solid-body silhouette.'],
            'The separate projecting features beyond the limb favor localized emission paths. A picture alone does not determine particle composition or reservoir depth.')
        choice(by_old[73], 'The attached Titan radar mosaic has dark patches that could include smooth liquid or smooth dry material. Which added measurement most directly tests whether their surfaces occupy level basin floors?',
            'Radar altimetry across patch interiors and their surrounding margins.',
            ['A disk-averaged atmospheric methane abundance.', 'An uncalibrated contrast stretch of the same radar mosaic.', 'A measurement of energetic particles above Titan.'],
            'Altimetry independently measures surface height and basin geometry. Radar darkness alone does not establish liquid composition; a level surface is supporting evidence, not unique proof of liquid.')
        i=by_old[66]
        old='A contrast boundary can mimic fractures; compositional mapping is needed before assigning the pattern a tectonic origin.'
        i['choices']=[('Surface color contrast alone measures the depth of the ocean beneath each lineament.' if c==old else c) for c in i['choices']]
    else:
        by_old[54]['stem']=by_old[54]['stem'].replace('Compare H1:', 'Europa experiences a periodically changing external magnetic field from Jupiter; assume independent plasma/background measurements are available. Compare H1:')
        by_old[11]['stem']=by_old[11]['stem'].replace('Assume the albedo and global heat redistribution are correct.', 'Assume the albedo and global heat redistribution are correct, steady energy balance holds, and internal heating is negligible.')
        by_old[58]['stem']='The attached Venus radar reconstruction contains broad curved and streak-like patterns. A planned VERITAS-style investigation must distinguish volcanic, impact and flow histories. Which combination uses its regional surface-mapping capabilities to test competing interpretations?'
        by_old[23]['stem']=by_old[23]['stem'].replace('A remote Venus spectrum','A hypothetical Venus Express spectrum')
        i=by_old[52]
        for field in ['answer','explanation']:
            i[field]=i[field].replace('global subsurface ocean','subsurface liquid-water environment or possible ocean').replace('a global ocean','a subsurface liquid-water reservoir or possible ocean')
        i['rubric_criteria']=[c.replace('global subsurface ocean','subsurface liquid-water environment or possible ocean').replace('a global ocean','a subsurface liquid-water reservoir or possible ocean') for c in i['rubric_criteria']]
        by_old[24]['stem']='Scientists compare two candidate layered outcrops within Perseverance’s reachable traverse area at Jezero Crater. They need regional geological context and detailed local context with cores. Which strategy combines the appropriate orbital and rover capabilities?'
        by_old[27]['stem']='A planner needs a mission designed for dozens of close Europa flybys plus radio-based gravity information. A separate investigation requires ice-sounding radar during an orbital phase around Ganymede. Which mission–instrument pairing satisfies both requirements?'
        by_old[78]['stem']='The attached synthetic spectrum was extracted once using a single reduction pipeline and a wavelength scale not checked against an external standard. In this experiment, either a calibration error or a reduction artifact can introduce apparent spectral features. Which follow-up most directly tests whether both minima persist independently of these two possible errors?'
        brief(by_old[74], 'The attached Titan mosaic contains a radar-dark region. Give one additional observation that would help distinguish liquid from another low-return terrain. Name one observation, not a life claim.', 'Repeat radar images showing changes in shoreline position or liquid-like extent.', 'Accept any one justified discriminating observation: temporal shoreline or extent changes, calibrated radar at different viewing geometries, a suitably interpreted specular reflection, or independent phase/composition-sensitive evidence. Do not require a compound observing plan or proof of liquid.')
        brief(by_old[35], 'Two ideal blackbody objects have thermal-spectrum peaks at 800 nm and 200 nm. Give T_800/T_200 as an exact fraction.', '1/4', 'Gives the requested temperature ratio 1/4; no working is required.', ('0.25',))
        brief(by_old[39], 'Worlds X and Y have the same radius and atmospheric gas. X has nine times Y’s mass and four times its absolute upper-atmosphere temperature, measured in kelvin. With v_escape proportional to √(M/R) and thermal speed proportional to √T, give (v_escape/v_thermal)_X divided by (v_escape/v_thermal)_Y.', '3/2', 'Gives the requested combined ratio 3/2; no working is required.', ('1.5',))
        brief(by_old[43], 'For a model 2A ⇌ B+C, Q=[B][C]/[A]². At one instant [A]=1, [B]=2 and [C]=1 in consistent concentration units, while K=1. State the net reaction direction toward equilibrium.', 'Toward A, or to the left.', 'States the net reverse direction, toward A, consuming B and C; no working is required.', ('Left', 'Reverse', 'Toward reactants'))
        brief(by_old[45], 'A model reaction follows ln k = (−Ea/R)(1/T) + ln A. A graph of ln k against 1/T has slope m. Give Ea in terms of m and R.', '−mR', 'Gives Ea=−mR or an algebraically equivalent expression; no working is required.', ('-m*R', '-mR'))
    return by_old


def written(item, stem, answer, criteria):
    item.update(stem=stem, answer=answer, explanation=answer, rubric_criteria=criteria,
                rubric='One point per requested component; accept scientifically equivalent reasoning and preserve correct method despite later arithmetic error. '+' '.join(criteria))


def choice(item, stem, answer, distractors, explanation):
    item.update(stem=stem,answer=answer,choices=[answer,*distractors],correct_index=0,explanation=explanation)
