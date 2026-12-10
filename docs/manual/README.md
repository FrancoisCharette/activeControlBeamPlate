# Active Control Beam & Plate — user manual

Active Control Beam & Plate is the companion app of a Ph.D. thesis on the active control of
beams and plates. It is being built one configuration at a time; this page describes what is in
it today.

## Installing

Download the latest release from
[github.com/FrancoisCharette/activeControlBeamPlate/releases](https://github.com/FrancoisCharette/activeControlBeamPlate/releases)
and run `activeControlBeamPlateSetup-<version>.exe`. It installs for you alone, without asking
for administrator rights, and adds Active Control Beam & Plate to the Start menu. If you would
rather not install anything, unzip `ActiveControlBeamPlate-<version>-portable.zip` anywhere and
run `ActiveControlBeamPlate.exe`.

The installer is not signed, so Windows SmartScreen may warn about an unrecognised app the first
time: choose **More info**, then **Run anyway**. Installing a newer version replaces the old
one; your settings are kept separately and survive upgrading or uninstalling.

## Starting the app

The app shows a splash screen with its name while it loads; the line along its bottom says what
it is doing. It closes by itself as the window appears.

## Beam and Plate

The window is divided by the structure being studied. Click **Beam** or **Plate** at the top to
switch between them. The open tab is the bold one under the coloured bar, and the page below it
is painted the same colour as the tab, so the two read as one surface.

Under each structure is a second row of tabs, marked the same way:

| Tab | What it is for |
|-----|----------------|
| **Configuration** | The structure itself, in two tabs of its own: **Parameters**, its geometry, materials and boundary conditions, and **Schematic**, the thesis's drawing of it, to look up what a symbol means |
| **Actuation** | How the structure is driven |
| **Sensing** | How its response is measured |
| **Active Control** | How its sound is controlled. Under Beam, through its volume displacement, in two tabs of its own: **Acoustic Radiation** and **Side View**; under Plate, **Acoustic Radiation** and **Structure Views** |

A page with no content yet says so. As the thesis's configurations are added, more pages may carry a further row
of tabs of their own, as Configuration does. Reading down the rows of open
tabs tells you where you are: the structure, then the part of the study, then the detail.

## The beam's dimensions

**Beam > Configuration > Schematic** shows Figure 2.1 of the thesis: the beam, the piezoceramic
actuator on its upper surface, the PVDF sensor on its lower surface, and the springs that hold
its ends. It is drawn in the same colours as the rest of the window - dark lines on a light
page, or light lines on a dark one - and changes with **Help > Theme**. The figure is the
original drawing, so its labels are in French; the key under it gives the English (Actionneur:
actuator, Poutre: beam, Capteur: sensor).

**Beam > Configuration > Parameters** holds everything the figure defines. The dimensions are
in millimetres, in three groups laid out like the columns of Table 2.2:

| Input | Symbol | What it is |
|-------|--------|------------|
| Beam > Length | L<sub>x</sub><sup>pt</sup> | The length of the beam |
| Beam > Width | L<sub>y</sub> | The width, the same for the beam, the actuator and the sensor |
| Beam > Thickness | L<sub>z</sub><sup>pt</sup> | The thickness of the beam |
| Actuator > Length, Thickness | L<sub>x</sub><sup>a</sup>, L<sub>z</sub><sup>a</sup> | The size of the actuator |
| Actuator > Position | x<sub>a</sub> | Where the actuator's centre is |
| Sensor > Length, Thickness | L<sub>x</sub><sup>c</sup>, L<sub>z</sub><sup>c</sup> | The size of the sensor |
| Sensor > Position | x<sub>c</sub> | Where the sensor's centre is |

A position is measured along x from the centre of the beam, where the figure puts the z axis,
and is negative towards the left end. The width and thicknesses are not drawn in the figure;
the thesis gives them in the text beside it and in Table 2.2.

Under the dimensions, **Materials** holds the rest of Table 2.2, with a column each for the
beam, the actuator and the sensor:

| Row | Unit | For |
|-----|------|-----|
| Density ρ | kg/m³ | All three |
| Young's modulus Y, real and imaginary part | N/m² | All three |
| Permittivity ξ | F/m | The sensor |
| d<sub>zx</sub> | m/V | The actuator and the sensor |
| e<sub>zx</sub> | N/(V·m) | The actuator and the sensor |

A dash marks what a part does not have: the beam is not piezoelectric. Young's modulus is
complex, its imaginary part being the damping, as Table 2.2 writes it in pairs. Small and large
values (190e-12, 71e9) can be typed in that form. e<sub>zx</sub> is close to d<sub>zx</sub> × Y
(equation 2.24); the two are kept as typed, not worked out from each other.

Under the materials, **End Supports** holds the six springs that hold the ends of the beam
(equation 2.25 of the thesis). At each end:

| Spring | Resists | Unit |
|--------|---------|------|
| Transverse, K<sub>V1</sub> / K<sub>V2</sub> | Movement up and down, w | N/m |
| Axial, K<sub>H1</sub> / K<sub>H2</sub> | Movement along the beam, u | N/m |
| Rotational, K<sub>T1</sub> / K<sub>T2</sub> | Rotation of the end, dw/dx | N·m/rad |

End 1 is the left end and end 2 the right. Each stiffness is complex, typed as its real part and
its imaginary part, which is the damping. 0 leaves the end free to move that way, and a very
large value holds it. These boxes take numbers like `1e12` or `2.5E6`, and their arrows multiply
or divide by ten. A stiffness or damping cannot be negative.

Each end has two buttons above its springs, so you need not work stiffnesses out by hand:

- **Condition** fills the end's real parts for a kind of support:

  | Condition | Transverse K<sub>V</sub> | Axial K<sub>H</sub> | Rotational K<sub>T</sub> |
  |-----------|------|------|------|
  | Free | 0 | 0 | 0 |
  | Pinned | held | held | 0 |
  | Roller | held | 0 | 0 |
  | Clamped | held | held | held |

  Roller is the thesis's simply supported beam of Table 2.1: held up and down, free to slide
  and to turn. A held spring is a million times stiffer than the beam itself is for that
  motion (EI/L³, EA/L or EI/L, from the beam's length, width, thickness and Young's modulus as
  they are on this page when you choose). A check on the beam of Table 2.2 puts its first
  three natural frequencies within 0.05 % of an ideal support at that level. These values are
  this app's recommendation: the thesis does not give any.
- **Damping** sets the end's imaginary parts to a loss factor η times the real parts, from 0 %
  to 10 % - the way Table 2.2 writes damping, where the beam's own is 0.5 %. A free spring
  stays 0. Choosing a new Condition keeps the damping you chose.

The buttons always say what the end's values are now. **Condition** names a support only while
the real parts are exactly the values it put there; change any of K<sub>V</sub>, K<sub>H</sub>
or K<sub>T</sub> by hand and it says Custom. **Damping** likewise names a level only while every
imaginary part is that level times its real part. Because the recommended stiffnesses are
scaled to the beam, changing the beam's length, width, thickness or Young's modulus also turns
a chosen condition to Custom: choose it again to fit the springs to the new beam.

The first time, the inputs hold the configuration of Table 2.2 (a 295 mm beam, a 25.38 mm
actuator at 131 mm, a sensor covering the whole beam) with every spring at 0: a free-free beam,
as in the thesis's experiments. **Restore Table 2.2 Values** puts all of that back, materials
included.

What you type is kept straight away and is there the next time the app opens. If the values
do not describe a beam that can be built - a transducer that runs past an end of the beam, or a
length, thickness or density of zero, a permittivity of zero - a line in red under the inputs says what is wrong, until it is
fixed.

## Driving the beam

**Beam > Actuation** says how the actuator on the Parameters tab is driven - chapter 2 of the
thesis. The actuator itself, its size, place and material, stays on Configuration > Parameters.

**Excitation**:

| Choice | What drives the beam |
|--------|----------------------|
| Asymmetric | The one actuator of Figure 2.1, on the upper surface. It moves the beam axially and transversely at once. Table 2.2's beam was driven this way |
| Symmetric, Pure Bending | A second actuator, identical to the first, facing it on the lower surface, driven 180° out of phase: the beam only bends |
| Symmetric, Pure Extension | The same pair driven in phase: the beam only stretches and shrinks |

**Applied Voltage**: the amplitude, in volts, and phase, in degrees, on the upper actuator. In a
symmetric excitation the lower one gets the same amplitude, at that phase plus 180° for pure
bending or the same phase for pure extension. It starts at 1 V and 0°, the voltage of the
thesis's simulations; its experiments drove the actuator with up to about 60 V.

**Frequency Band**: the start, end and step, in Hz, of the frequencies the response is worked
out at. It starts at 1 to 3200 Hz in 1 Hz steps - the band of chapter 2's figures; 0 Hz is left
out because a beam with free ends has no static response to work out. The line under it says
how many frequencies that is.

A line in red says what cannot be used: no voltage, a band that holds no frequency or millions
of them, and a symmetric excitation whose lower actuator would sit on the sensor. Table 2.2's
sensor covers the whole lower surface, so with it only the asymmetric excitation fits: shorten
or move the sensor on the Parameters tab to make room. **Restore Default Values** puts the
starting values back. As everywhere, what you choose is kept for the next time.

### The mean square velocity

At the bottom of **Beam > Actuation**, the graph shows how hard the beam vibrates across the
frequency band: its transverse mean square velocity ⟨ẇ²⟩, the average over the beam and over
time of the square of its up-and-down velocity (equation 2.30), on a logarithmic scale like
Figure 2.8 of the thesis. It is worked out for everything on Configuration > Parameters and on
this tab, and again a moment after any of it changes; the window stays usable meanwhile. The
line under the graph says how long that took and lists the beam's natural frequencies inside
the band.

The curve is for the voltage above it. With the default 1 V it reads as the thesis's figures
do, per volt squared.

Move the mouse over the graph to read it: a dashed line and a dot follow the pointer along the
curve, with a label giving the frequency and the mean square velocity at that point - the
nearest frequency worked out, so with a 1 Hz step it moves in steps of 1 Hz. The label moves to
the other side of the dot near the edges, and the cursor goes when the pointer leaves the
graph.

It comes from the model of chapter 2 (A.C.P.A.): the beam's axial and transverse movement are
each written as a sum of polynomials (equations 2.26 and 2.27), and equation 2.29 is solved for
them at every frequency. **Axial Terms, P** and **Transverse Terms, Q** set how many
polynomials are used - about twice as many as there are modes in the band; the thesis used 6
and 18, and so does the app to start with.

For the beam of Table 2.2 held by nothing (free-free), the graph matches the thesis: its peaks
fall at the natural frequencies of Table 2.3 (within 0.1 %), and between the peaks its levels
are those of Figure 2.8. How high the peaks rise depends on the damping - the imaginary part of
the beam's Young's modulus on the Parameters tab - and on how finely the band is sampled.

#### Recreating Figure 2.8

With the starting values the peaks come out lower than in Figure 2.8: the fifth one about
1×10⁻⁵ against the figure's 2×10⁻⁴. That is not the model. The thesis gives the beam's damping
as about 0.5 % (section 2.5, and Table 2.2's Young's modulus, 71×10⁹ + j 35.5×10⁷), and with it
the fifth peak cannot rise above 1.1×10⁻⁵ however finely the band is sampled - that is its
exact height. Figure 2.8's peaks need about five times less damping.

Its peaks are reproduced, within a factor of about 1.6 each, by:

1. On **Configuration > Parameters > Materials**, the beam's Young's modulus **imaginary part:
   7.1e7** - a loss factor of 0.1 %.
2. On **Actuation > Frequency Band**: **Start 2 Hz**, **End 3200 Hz**, **Step 2 Hz**.

| Peak | Mode 1 | Mode 2 | Mode 3 | Mode 4 | Mode 5 |
|------|--------|--------|--------|--------|--------|
| Figure 2.8 (read off the figure) | 1.1e-7 | 1.7e-6 | 6.0e-6 | 1.1e-4 | 2.0e-4 |
| Starting values (0.5 %), exact peaks | 1.4e-7 | 8.8e-7 | 2.8e-6 | 6.1e-6 | 1.1e-5 |
| 0.1 %, every 2 Hz from 2 Hz | 1.6e-7 | 2.2e-6 | 1.5e-5 | 7.2e-5 | 1.7e-4 |

Both settings matter. Light damping makes the upper peaks tall; sampling every 2 Hz makes the
lower ones short, because with so little damping they are only a fraction of a hertz wide and
fall between the frequencies worked out. Where the samples fall matters too: the same 2 Hz step
started at 1 Hz gives quite different lower peaks. So Figure 2.8 was most likely computed with
lighter damping than the 0.5 % the thesis states, on a coarse frequency grid - and peak heights
read off a plotted curve are a weak way to compare two models. The natural frequencies and the
levels between the peaks, which do not depend on either, are where the app and the thesis
agree.

To go back to the thesis's stated values, use **Restore Table 2.2 Values** on the Parameters
tab and **Restore Default Values** on Actuation.

Nothing is drawn while a value on this tab or on the Parameters tab has a problem: the curve
would be of a beam that cannot be built.

## What the sensor measures

**Beam > Sensing** has three tabs: **Shaped PVDF Sensor**, **Surface Strains** and **PVDF Sensor
Output**. **Surface Strains** shows what the sensor on the beam's lower surface picks up across
the frequency band, like Figure 2.12 of the thesis; it is described here. The other two are
described in the next two sections.

The sensor's voltage is the integral, over its length, of how much the beam's surface stretches
under it (equation 2.35). That stretching has two causes, and the graph draws each one apart:

| Curve | Line | What it is |
|-------|------|------------|
| **Total** | solid | The sensor's voltage: the two components added, with their phases |
| **Axial Component** | dotted | The stretching from the beam's axial movement |
| **Transverse Component** | dashed | The stretching from its bending |

The curves are worked out for the same beam and actuation as the mean square velocity, with
the polynomial terms set on Actuation, and again a moment after anything on Configuration >
Parameters or Actuation changes. The cursor works as on Actuation, and gives all three values
at the frequency under the pointer. Nothing is drawn while a value on either tab has a problem.

What the graph shows is why the sensor reads what it reads. The axial component is about
constant across the band, because the beam's first axial resonance is far above it (near
8650 Hz). Near a transverse resonance the bending swamps it. Near a transverse anti-resonance
the bending falls away, and the axial part is what the sensor reads - which is why, as section
2.5.2 says, the axial strains decide the sensor's response there. The total dips where the two
parts cancel each other.

For the free-free beam of Table 2.2 the dips fall where the thesis has them:

| | Figure 2.12 | App |
|--|-------------|-----|
| Total | about 1140 and 2930 Hz | 1141 and 2948 Hz |
| Transverse component | about 1100 and 2800 Hz | 1104 and 2801 Hz |

**Figure 2.13** is the same graph with the actuator 3 cm from the beam's centre: on
**Configuration > Parameters**, set the **actuator position to 30 mm**. The total then dips near
1330 and 2910 Hz, and the transverse component near 2060 Hz, as in the figure.

The levels are not quite the thesis's. With 1 V on the actuator the axial component comes out
at 1.8×10⁻⁴ V, where Figure 2.12 draws 2.5×10⁻⁴; all three curves, and Figure 2.9's sensor
voltage, which is the same total, sit about 1.37 times higher in the thesis than here, at every
frequency. A constant factor like that points to the sensor's scale, e_zx L_z / (ξ L_x) in
equation 2.35, rather than to how the beam moves: between the peaks the app's mean square
velocity is within about 25 % of Figure 2.8's - a beam moving about 12 % more, not less. Table
2.2's sensor values give the app's level, so the thesis most likely computed its figures with a
somewhat different sensor constant; the text does not say which. The shapes, and where the dips
fall, do not depend on that scale.

## A sensor shaped to measure volume displacement

**Beam > Sensing > Shaped PVDF Sensor** shows how a PVDF film cut to a particular shape measures
the beam's volume displacement - chapter 3, Figures 3.3 to 3.6.

A PVDF film's voltage is the sum of the strain under it. Cut to a shape - wide in some places,
narrow in others - it counts the strain more where it is wide: the shape is a filter. Chapter 3
chooses the shape so the film's voltage follows the volume displacement, the beam's
displacement summed over its length, which is what radiates sound. The tab shows three graphs,
laid out as the thesis's figures are:

| Graph | What it is |
|-------|------------|
| **Strain of the Mode** | How the chosen mode bends the beam along its length |
| **Sensor Shape (Filter)** | The film's half-width along the beam, F̂(x), widened until it touches the beam's edges |
| **Filtered Strain** | The two multiplied: what the film adds up |

**Odd Mode** at the top chooses the mode: 1, 3, 5, 7 and on, each with its natural frequency.
The filter is the same for every mode - it is one film - so only the first and last graphs
change. **Beam** chooses the beam the film is shaped for:

- **Homogeneous, Simply Supported (Figures 3.3 to 3.6)** is the beam of the figures: the beam
  alone, with the length, width, thickness and material of Configuration > Parameters, held
  simply supported at both ends. The film is then a parabola, as Figure 3.2's first shape.
  Mode 1 is Figure 3.3, mode 3 Figure 3.4, mode 5 Figure 3.5 and mode 7 Figure 3.6, and the
  values match theirs.
- **As on Configuration > Parameters** is the beam as that tab describes it: its supports, and
  the actuator and sensor bonded on it, which change the modes and so the shape (section 3.3
  compares the two). A beam that can move as a rigid body - free at both ends, as Table 2.2's
  beam starts - has no such sensor: no strain is felt as it moves, yet its volume displacement
  changes. The tab says so instead of drawing; hold the ends on the Parameters tab.

A negative width means the film is turned over there, as where Figure 3.2's shapes cross.

Two things are drawn as the thesis draws them, and are worth knowing when comparing:

- The modes' strain is the second derivative taken in the polynomials' own variable, 2x/L
  (equation 3.6), not in x: it is (L/2)² times the derivative in x. That is the only way the
  figures' numbers come out - about 6.4 for mode 1 rather than 295.
- Equation 3.16 prints its denominator as the integral of the strain; it is the integral of the
  strain squared, as equation 3.15 gives it. The app uses the square - without it the simply
  supported beam's film is not the parabola of Figure 3.2.

The modes come from the same polynomials as the rest of chapter 2, with the terms set on
Actuation. Their higher modes drift off, so only the odd modes up to half the transverse terms
are offered - modes 1 to 9 with Q = 18, whose frequencies are within 0.5 % of a simply supported
beam's exact ones. The cursor works on each graph as on the others. The choice of beam and mode
is kept for the next time.

## Two shaped sensors compared

**Beam > Sensing > PVDF Sensor Output** puts two of those films on one beam and graphs, across
the frequency band, their voltages, as Figure 3.9 does, and below that the volume displacement
each one reports, as Figure 3.12 does:

| Curve | Line | The film's shape is designed for |
|-------|------|----------------------------------|
| **Shaped for the Beam With Actuators** | solid | the beam with its actuators bonded on: its own modes |
| **Shaped for the Beam Without Actuators** | dotted | the same beam alone - the shape one would cut not allowing for the actuators |

Both films sit on the same beam, the one with its actuators, which is driven by an actuator and
bent only: the films read its bending strain, as equation 3.10 writes it, and the strain of its
axial movement is left out, as in Figure 3.9. The films are taken as too thin to change the
beam. The voltage is for the voltage driving the beam, and the cursor reads both films at once.

**Beam** chooses the beam:

- **Table 3.2, Two Actuators (Figures 3.7 to 3.9)** is the thesis's: 295 × 12.67 × 3.26 mm,
  pinned at one end and on a roller at the other (Figure 3.7), with two 28.1 mm actuators on
  top at x = 74.2 mm (primary, driven with 1 V) and x = -10.5 mm (secondary, not driven), and a
  0.028 mm film. Table 3.2 gives no permittivity for the film; Table 2.2's, 106 pF/m, is used.
  Only the frequency band and the polynomial terms on Actuation are used with it.
- **Table 3.4, Clamped-Free (Figures 3.11 and 3.12)** is the beam of Figure 3.12: 300 × 25.5 ×
  3.21 mm, clamped at x = -150 mm and free at the other end, with two actuators of 21.3 mm at
  x = 80.6 mm (primary, driven) and x = 10.6 mm (secondary). Each actuator is four 9 mm
  elements, two on each face either side of the film, the faces driven 180° apart, so the beam
  bends only (Figure 3.11). The film is a quarter of the beam wide at its widest, not half, to
  leave the actuators room. Set **End** on Actuation to **1600 Hz** for Figure 3.12's band.
- **As on Configuration > Parameters and Actuation** is your beam, with its actuator and
  sensor, driven as on Actuation; the film is the Parameters tab's sensor material and
  thickness. As on the Shaped PVDF Sensor tab, a beam that can move as a rigid body has no such
  sensor, and the tab says so.

**Signal** chooses how a film's voltage is worked out. The two ways differ, and which one is
believed changes what the graph says:

- **Modal Sum, Eq. 3.14 (as Figure 3.9)** is how the thesis computed the figure: each mode's
  amplitude times its shape coefficient α̂ₙ. It counts on the modes' strains being orthogonal
  (equation 3.2b). That holds for a homogeneous beam, but not exactly once actuators are bonded
  on. By construction, it reads the film shaped for the actuators as the exact volume
  displacement, so the other film is the one that wanders.
- **Film Integral, Eq. 3.10** integrates each film's width times the strain along the beam,
  which is what a film reads, and needs no such assumption.

With Table 3.2's beam, the modal sum gives Figure 3.9: the same resonances, near 85, 338, 761,
2112 and 3040 Hz; the two films agreeing below about 2400 Hz except near the dip at 400 Hz; and
above it the film shaped for the actuators dipping near 2640 Hz and the other near 3000 Hz
(the figure: about 2660 and 2900 Hz).

The film integral tells the opposite story. The film shaped for the beam alone - for a simply
supported beam, the parabola - follows the beam's volume displacement within 10 % over 95 % of
the band. That is because, integrated by parts, a parabola that is zero at simply supported
ends reads the integral of w whatever the actuators do to the modes. The film shaped for the
actuators follows it within 10 % over only 13 % of the band: its shape was corrected with the
orthogonality the actuators break. So under this model - bending only, the film too thin to
matter, ends held by stiff springs - Figure 3.9's conclusion holds for the modal sum, not for
what the films read.

### The volume displacement graph

The lower graph is Figure 3.12's kind of result. Its solid line is the beam's volume
displacement, its displacement summed over its length times its width (equation 3.9), in m³
for the voltage driving it. Each film's line is the volume displacement that film reports:
its voltage divided by the volts per m³ it was designed to give. A perfect volume displacement
sensor lies on the solid line; where a film's line leaves it, the film misreads. Figure 3.12
draws the same solid line from the model, a laser measurement of it, and the measured film -
there are no measurements here, so the films' lines play the measured film's part.

With **Modal Sum**, the film shaped for the actuators lies exactly on the volume displacement,
by construction, and the other film leaves it near the dips. With **Film Integral** it is the
other way round on both of the thesis's beams: the film shaped for the beam alone stays within
10 % of the volume displacement - across the whole band on Table 3.4's beam - while the film
shaped for the actuators wanders, reading about a hundred times too little near 945 and
1450 Hz on Table 3.4's beam. Figure 3.12's measured film also leaves the volume displacement off resonance; the
thesis puts that down to how the film was cut and placed, and the model's departures do not
follow the measured ones, so they are not offered as the explanation.

Table 3.4's beam resonates at 28, 182, 510 and 996 Hz, where Figure 3.12 peaks (about 28, 180,
505 and 990 Hz), and its volume displacement has the figure's shape. Its level is about 10.5
times the figure's at every frequency - 8.5×10⁻¹¹ against 8×10⁻¹² m³ per volt at 330 Hz, for
instance. A constant factor like that is a scale outside the model, such as how the primary
voltage was taken; the thesis does not say, so compare shapes and frequencies, not levels.
Figure 4.11, from the same beam and model, agrees with the app's volume displacement within
about 40 % (see Active Control > Acoustic Radiation), so the factor is Figure 3.12's own.

### Levels

The voltages are volts per volt on the primary actuator, with every constant of equation 3.14 in:
about 7 µV at 1600 Hz. Figure 3.9's axis runs about ten decades lower (about 5×10⁻¹⁴ there),
while Figure 3.10's volume displacement curve, for the same beam, sits about fifty times
higher; the thesis does not give the scale it used, so compare shapes and frequencies, not
levels.

The choices of beam and signal are kept for the next time. Both graphs have a cursor.

## Active control of the volume displacement

**Beam > Active Control** is chapter 4: a secondary actuator cancels the beam's volume
displacement while a primary one excites it. It has two tabs of its own: **Acoustic
Radiation**, where the sound the beam radiates is compared before and after over a band, and
**Side View**, where the beam and the sound over it are seen at one frequency.

On **Acoustic Radiation**, **Beam** chooses one of the thesis's two controlled beams:

- **Table 3.2, Simply Supported (Figures 4.2 to 4.6)** - the beam of Figure 3.7;
- **Table 3.4, Clamped-Free (Figures 4.7 to 4.11)** - the beam of Figure 3.11. Set **End** on
  Actuation to **1600 Hz** for the figures' band.

Only the frequency band and the polynomial terms on Actuation are used: the beams are the
thesis's own, and the primary actuator always gets 1 V. The graphs are worked out the first
time Acoustic Radiation is shown - a few seconds' work - and again when the band, the terms or the beam
change.

There are five graphs, in the thesis's order: two by two when the window is wide enough - the
efficiencies on the left, power and velocity on the right, the volume displacements across the
bottom - and one above another when it is not. A graph short of room for a label at every decade labels every second one.

**Modal Radiation Efficiencies** (Figures 4.2 and 4.7) shows, for each of the
first five bending modes, how well it radiates sound: the power it radiates over what a piston
of the beam's size moving as fast would radiate (equation 4.14), against k₀Lₓ, the beam's
length measured in acoustic wavenumbers, on log scales. A mode with a volume displacement rises
as (k₀Lₓ)², like a monopole, 6 dB per octave; one without rises faster, 12 dB per octave, like a
dipole. Volume displacement control only reaches the first kind. On the simply supported beam
the odd modes are monopoles and the even ones dipoles, so control works at low frequency, up to
where the curves cross, near k₀Lₓ = 1.4 (section 4.4.1); on the clamped-free beam all the modes
are monopoles.

**Radiated Power Before and After Control** (Figures 4.3 and 4.8) is the sound
power the beam radiates into the half-space above it (equation 4.6), in W for 1 V on the
primary actuator - before control, and with the secondary actuator at the voltage that cancels
the volume displacement (equation 4.19). The cursor gives both and the reduction in dB. The
monopole modes' peaks go; the dipole ones stay, and a mode the primary barely excited can stand
out after (mode 4, near 1340 Hz, on the simply supported beam). Where the secondary actuator
can hardly change the volume displacement, it needs a large voltage and control fails - near
600 Hz on the clamped-free beam.

The last two graphs tell why the power changed, since it is the radiation efficiency times the
mean square velocity, times what a piston of the beam's size radiates (equation 4.14).
**Radiation Efficiency Before and After Control** (Figures 4.4 and 4.9) is the beam's own
efficiency over the band, against frequency on log scales; **Mean Square Velocity Before and
After Control** (Figures 4.5 and 4.10) is how hard it vibrates, averaged over its length
(equation 2.30), in m²/s² for 1 V. Where the power falls with the efficiency, control has
left the beam moving in modes that radiate poorly: on the simply supported beam, below about
250 Hz, the efficiency's slope turns from a monopole's 6 dB per octave to a dipole's 12, as
section 4.4.1 says. Where the power falls with the velocity, control has cut the vibration -
between 480 and 1200 Hz on that beam. On the clamped-free beam the efficiency falls by two to
five decades below 300 Hz, and near 600 Hz the velocity soars, from the large voltage
the secondary actuator needs there.

**Volume Displacements** (Figures 4.6 and 4.11) shows why the secondary actuator needs it: the
volume displacement (equation 3.9) each actuator gives on its own with 1 V, and the beam's after
control, in m³. After control it is zero - equation 4.19 cancels it exactly - so, as in the
thesis, that curve lies along the bottom of the graph, and the cursor reads it as 0. Where the
secondary's curve dips far below the primary's, the secondary barely changes the volume
displacement, and cancelling the primary's takes a large voltage: near 3100 Hz on the simply
supported beam, near 600 Hz on the clamped-free one. Where the primary's dips, there is little
to cancel.

The beam is taken as set in an infinite baffle, radiating into air at 20 °C, 1.21 kg/m³ and
343 m/s; the thesis does not give the air it used. With these, the app gives Figures 4.2 and
4.7's efficiencies within about 15 %, Figure 4.3's power between the peaks within about 20 %,
and Figure 4.8's within about a factor of two. Figures 4.4 and 4.5 come within about 20 %, and
Figure 4.9 too; Figure 4.10's velocities, like Figure 4.8's power, within about a factor of two.
Figure 4.6's volume displacements come within about 20 %, with their dips where the figure has
them, and Figure 4.11's within about 40 %. The peaks' heights depend on how finely the band is
sampled, as for Figure 2.8.

The choice of beam is kept for the next time.

### Side View

**Side View** is the thesis's section 4.5: the beam at one frequency, before and after
control, as Figures 4.17 to 4.22 show it.

- **Beam** chooses **Table 3.4, Clamped-Free**, the beam of section 4.5, or **Table 3.2, Simply
  Supported**.
- **Frequency** is any frequency from 1 Hz to 5000 Hz; type it and press Enter, or step it.
- **Thesis Example** jumps to one of the six figures - 100, 180, 400, 505, 625 and 988 Hz on
  the clamped-free beam - and reads **None** at any other beam or frequency. The group's title
  names the figure when there is one.

As on Acoustic Radiation, the primary actuator gets 1 V, the secondary the voltage that cancels
the volume displacement (equation 4.19), and only the polynomial terms on Actuation are used.
Nothing is worked out until the tab is shown; then it takes a moment. The status line says what
voltage the secondary needed.

The **table** gives three levels before and after control, and the difference - the reduction,
negative where control made things worse, as at 625 Hz:

- **Mean Square Velocity** - how hard the beam vibrates (equation 2.30), in dB re 1 m²/s²;
- **Volume Displacement** - in dB re 1 m³. The thesis's tables call it volume velocity, but
  their numbers are the displacement's. After control it is cancelled, so it reads **−∞** and
  the difference **—**;
- **Normalized Pseudo-Power** - the sound over the quarter circle (equation 4.21), weighted
  toward the angles that hold more of the half-space, and normalized so a pressure the same at
  every angle gives its own level in dB.

**Pressure in the Beam's Longitudinal Plane, at 1.2 m** is the sound pressure level, in dB SPL
(re 20 µPa rms), on a quarter circle 1.2 m from the beam's middle: from θ = 0°, straight up,
to 90°, along the beam toward its right end. The farther from the centre, the louder; rings are
10 dB apart over 80 dB, labelled every 20. The beam is drawn along the bottom between its two
infinite baffles, with a hatched wall where it is clamped and a triangle where it is pinned.
Before control the pattern is usually a monopole's, loud straight up; after, with no volume
displacement left, a dipole's or higher, quiet straight up and louder toward the beam's
length. Point at it for the levels along the nearest degree.

**Transverse Deflection** is the beam's shape, w(x), in m, at the moment the primary's voltage
peaks, before and after control. After control the beam's areas above and below zero cancel:
that is what a zero volume displacement looks like.

When the window is wide enough the two plots stand side by side; when it is not, one above the
other.

The pressure levels the app gives stand about 36 dB below the thesis's, at every frequency -
the thesis's pressure is a constant factor above what its own volume displacements give, so the
gap is the thesis's scale, not the beam's. Compare reductions and patterns, which do agree: the
reductions in velocity and pseudo-power come within 2 dB of Figures 4.17, 4.19, 4.21 and 4.22's
tables. At 180 and 505 Hz, which sit on the thesis's resonances, the app's resonances are a few
hertz higher, so its reductions come within 6 dB. The levels before control - velocity and
volume displacement - come within 3.5 dB. Figures 4.23 to 4.28 are measured on the real beam,
so they are not reproduced; set the frequency to theirs to compare.

The choice of beam and frequency is kept for the next time.

## The plate

**Plate > Configuration > Schematic** shows Figure 5.1 of the thesis: a rectangular plate held
along each edge by springs, with one actuator at (X<sub>a</sub>, Y<sub>a</sub>). On the right,
section A-A shows that the actuator is a pair of piezoceramics, one on each face of the plate.
Like the beam's figure, it is drawn in the window's own colours, and the key under it gives the
English for its French labels (Plaque: plate, Actionneur: actuator, Conditions limites:
boundary conditions, Coupe A-A: section A-A).

The figure has no sensor; the plate's PVDF strips are on Plate > Sensing > Schematic (see
*The plate's sensors*).

Under it is Figure 6.6, the clamped plate the thesis's experiments were done on. On the left
is its front, (a), with the primary and secondary actuators and the PVDF strip along x; on the
right its back, (b), with the strip along y. Each is a diagram beside a photo of the real plate
in its frame. In the thesis the front sits above the back; here they are side by side, so the
figure fits under Figure 5.1. The diagrams are drawn in the window's colours like the other
figures, and the key under the caption translates their labels (Actionneur primaire: primary
actuator, Actionneur secondaire: secondary actuator, Plaque: plate, PVDF //X, //Y: the PVDF
strip along x, along y). The photos keep their own colours.

**Plate > Configuration > Parameters** is Table 5.1 of the thesis, laid out as it is printed: a
column each for the primary actuator, the secondary actuator and the plate.

| Row | Unit | For |
|-----|------|-----|
| Length L<sub>x</sub>, Width L<sub>y</sub>, Thickness L<sub>z</sub> | mm | All three |
| Density ρ | kg/m³ | All three |
| Young's modulus Y, real and imaginary part | N/m² | All three |
| Poisson's ratio ν | - | All three |
| e<sub>zx</sub> | N/(V·m) | The actuators |
| d<sub>zx</sub> | m/V | The actuators |
| Position x<sub>a</sub>, y<sub>a</sub> | mm | The actuators |

An actuator is a pair of identical piezoceramics at the same place, one on each face of the
plate, so its values are those of one of them. Its position is that of its centre, measured
from the centre of the plate, x along the length and y along the width. Young's modulus is
complex: its imaginary part is the damping. Large and small values (63e9, 210e-12) can be typed
in that form.

Under the table, **Edge Supports** holds the springs Figure 5.1 draws along each edge of the
plate: a transverse one (N/m²), which resists the edge moving out of the plane, and a rotational
one (N/rad), which resists it turning, both per metre of edge and both complex. Table 5.1's
plate is simply supported - held transversely and free to rotate - but the thesis does not give
the stiffness values, so they start at this app's Simply Supported springs (below) on all four
edges.

As on the beam, each edge has two buttons above its springs, and **All Edges**, at the top, does
the same to the four edges at once:

- **Condition** fills the real parts: **Free** (both 0), **Simply Supported** (held out of the
  plane, free to turn - Table 5.1's plate) or **Clamped** (both held). A held spring is a
  million times the plate's own stiffness across that edge, D/L³ transversely and D/L in
  rotation, with D = E h³ / 12(1 - ν²) and L the plate's length for the x edges or its width
  for the y edges, from the values on this page when you choose. A Rayleigh-Ritz check on the
  plate of Table 5.1 puts its first six natural frequencies within 0.1 % of ideal edges at
  that level, and its first simply supported mode at 76.8 Hz against the thesis's 77.5 Hz
  (Table 5.2). These values are this app's recommendation, not the thesis's.
- **Damping** sets the imaginary parts to a loss factor η times the real parts, 0 % to 10 %.

The buttons say what the values are now: Custom once you change a value by hand, or the plate
the values were worked out for, and Mixed on All Edges when the edges differ.

As on the beam's page, what you type is kept and comes back next time, **Restore Table 5.1
Values** puts the table back (simply supported), and a line in red says when the values do not
describe a plate that can be built: an actuator past an edge, two actuators overlapping, a size
of zero, a Poisson's ratio outside -1 to 0.5.

Plate > Active Control has two tabs, **Acoustic Radiation** - the sound the plate radiates
before and after control, *Active control of the plate's volume displacement* below - and
**Structure Views** - the plate and the sound over it at one frequency, *Structure Views* below.

## Driving the plate

**Plate > Actuation** drives the plate of the Parameters tab and shows how it responds, as
Figures 5.2 and 5.3 of the thesis do. The actuators themselves, their size, place and material,
stay on Configuration > Parameters.

- **Driven Actuator**: **Primary** or **Secondary**. Each is a pair of piezoceramics, one on
  each face, driven 180° apart, so the plate only bends. The other stays on the plate, undriven.
  Figures 5.2 and 5.3 drive the primary.
- **Applied Voltage**: the amplitude across each piezoceramic, in volts. It starts at 1 V, so
  the graphs read per volt, as the thesis's do.
- **Frequency Band**: start, end and step, in Hz. It starts at 1 to 800 Hz in 1 Hz steps, the
  band of the figures; 0 Hz is left out, as on the beam.

A line in red says what cannot be used, **Restore Default Values** puts the starting values back,
and what you choose is kept for the next time.

### The two graphs

At the bottom, two graphs over the band, on logarithmic scales: **Mean Square Velocity**
(Figure 5.2), ⟨ẇ²⟩ averaged over the plate and over time (equation 5.11), and **Volume
Displacement** (Figure 5.3), the size of the volume the plate sweeps (equation 5.13). Each has
two curves, the two models the thesis compares:

- **Static Model [Kim et al. 1991]**: a plate simply supported on all four edges, the actuators
  weightless - they only bend it, with a moment worked out from a static balance (equations
  5.15 to 5.17, using d<sub>zx</sub>). That model holds for no other plate, so its curve is
  drawn only while all four edges on the Parameters tab are **Simply Supported**, damped or not
  - as they start. Set any edge to anything else, by its Condition button or by typing a
  spring, and the curve, its legend entry and its value under the cursor go; the line under
  the graphs says why. Set the four back to Simply Supported and it returns.
- **P.A.E.P. Model**: the thesis's own (equation 5.10 and appendix B, using e<sub>zx</sub>). The
  plate is as the Parameters tab describes it, edge springs included, and both actuators add
  their mass and stiffness where they sit. Its displacement is a sum of polynomials:
  **Terms Along x, P** and **Terms Along y, Q** set how many. Twelve each, to start with, put
  the natural frequencies to 800 Hz within 0.15 Hz of where more would.

They are worked out a moment after anything on this tab or the Parameters tab changes, in a
fraction of a second. The line under the graphs lists the P.A.E.P. natural frequencies in the
band. Point at a graph for both models' values at that frequency. In a narrow window the graphs
stand one above the other.

As in the thesis, the two models agree on the mean square velocity: the actuators are too light
and too small to move the plate's natural frequencies. The volume displacement is more
sensitive. The static model sees only the modes odd in both directions, which displace a volume;
P.A.E.P., with the actuators' mass and stiffness, also shows small peaks at the others - (2,1),
(1,2), (2,2), (4,1) and (4,2) - as Figure 5.3 does.

With the starting values, the app's natural frequencies are Table 5.2's P.A.E.P. column within
1.1 % for the first, 76.7 Hz against 77.5 Hz, and within 0.5 % for the next eleven. Between the
peaks both curves lie within 15 % of Figures 5.2 and 5.3. The models part by up to 45 % near
the (3,3) mode, about 690 Hz, as the figure's do. The peaks' heights depend on how finely the
band is sampled, as for Figure 2.8: the plate's damping is the imaginary part of its Young's
modulus, 0.5 % in Table 5.1.

Nothing is drawn while a value on this tab or on the Parameters tab has a problem.

## The plate's sensors

**Plate > Sensing** has two tabs, **Schematic** and **Volume Displacement**.

**Schematic** shows Figure 6.3 of the thesis: two strips of PVDF film on the plate, shaped so
that together they measure its volume displacement. One runs along x, the other along y, and
each is narrower or wider along its length. The figure is there to look up what the symbols in
the strips' equations (6.11 to 6.17) stand for, and the key under its caption says it in words:

| Symbol | What it is |
|--------|------------|
| x, y | Positions on the plate, from its corner, along its length L<sub>x</sub> and its width L<sub>y</sub> |
| y<sub>ct</sub> | Where the strip along x runs: its axis of symmetry |
| x<sub>ct</sub> | Where the strip along y runs: its axis of symmetry |
| 2μ<sub>x</sub>, 2μ<sub>y</sub> | The widest each strip may be |
| F̂(x), F̂(y) | Each strip's shape, between -1 and 1; the strip along x is 2μ<sub>x</sub>F̂(x) wide at x (eq. 6.11), the strip along y 2μ<sub>y</sub>F̂(y) at y (eq. 6.17) |

Like the other figures it is drawn in the window's own colours, and a second key gives the
English for its French labels (Plaque: plate, Bandes de film PVDF: PVDF film strips).

**Volume Displacement** shapes those strips and shows what they put out, as Figure 6.4 does.

At the top, **Plate** chooses the plate the strips go on:

- **Table 5.3, Clamped (Figure 6.4)** - the plate of the thesis's chapter 6, clamped on all four
  edges, driven by its secondary actuator at 1 V from 100 to 500 Hz, worked out with 12 × 12
  terms. Its first seven natural frequencies are within 0.5 % of Table 5.4's P.A.E.P. column.
- **As on Configuration and Actuation** - the plate of Configuration > Parameters, driven as
  Plate > Actuation says: its actuator, voltage, band and terms. A problem on either of those
  tabs then stops the graphs too.

**PVDF Strips** places them, in mm from the plate's corner as Figure 6.3 does:

| Input | What it is | Figure 6.4 |
|-------|------------|-----------|
| Strip Along x, at y<sub>ct</sub> | Where the strip along x runs | 180 mm |
| Strip Along y, at x<sub>ct</sub> | Where the strip along y runs | 240 mm |
| Widest Half-Width, μ | μ<sub>x</sub> = μ<sub>y</sub>: each strip is 2μ wide where its shape reaches ±1 | 10 mm |
| Terms of F̂(x), R | The terms of F̂(x), eq. 6.11 | 4 |
| Terms of F̂(y), S | The terms of F̂(y), eq. 6.17 | 3 |

Equation 6.22 asks the strips' summed charge to be the volume displacement of each of the
first R + S modes, so R + S is also the number of modes the strips are shaped for - seven for
Figure 6.4, as in the thesis. The thesis does not say how it split them between R and S; 4 and
3 are this app's choice. Each strip must lie on the plate: its axis more than μ from either
edge. A line in red says when it does not. **Restore Figure 6.4 Values** puts them all back.
What you type is kept.

The graphs:

- **Shape of the Strip Along x** and **Along y** (Figures 6.4a and b) - each strip's shape F̂,
  drawn as its outline ±F̂ along the plate. Equation 6.22 fixes the shapes but not their size,
  so they are scaled together until the wider strip reaches ±1. Where F̂ is negative the film is
  laid the other way up; the cursor marks it (+) or (−).
- **Sensor Signal and Volume Displacement** (Figure 6.4c) - the strips' charge worked out across
  their real width (equations 6.13 and 6.18), given as the volume it stands for (equation 6.21),
  beside the plate's volume displacement (equation 6.7), per volt. Where the two curves lie on
  each other the strips are a volume displacement sensor; where they part, they are not.

The status line lists the modes the strips are shaped for.

How this differs from the thesis:

- The thesis shaped the strips from **measured** mode shapes, and compared their signal with
  the **measured** volume displacement. The app has no measurements, so both come from the
  P.A.E.P. model.
- The thesis gives the film's e<sub>zx</sub> (0.05 N/(V·m), Table 3.4) but not e<sub>zy</sub>,
  across each strip; it is taken equal to e<sub>zx</sub>.

The result is not the thesis's curve. With the P.A.E.P. modes, Figure 6.4's strips follow the
volume displacement closely at its resonances and within a factor of two between them, up to
about 420 Hz; the thesis found its strips, shaped from measured modes, did not.
Equation 6.22 is sensitive to the mode shapes it is given, and measured ones differ from the
model's: on the real plate the (2,2) mode comes before the (3,1) mode.

## Active control of the plate's volume displacement

**Plate > Active Control > Acoustic Radiation** is chapter 7: as on the beam, a secondary
actuator cancels the plate's volume displacement while a primary one excites it with 1 V.

**Plate** chooses the plate:

- **Table 5.3, Clamped (Figures 7.1 and 7.2)** - the clamped plate of chapters 5 and 6, from
  10 to 500 Hz in 0.5 Hz steps, with 12 × 12 polynomial terms;
- **As on Configuration and Actuation** - the plate of Configuration > Parameters, over the band
  and with the terms on Plate > Actuation. The primary actuator always excites it at 1 V and
  the secondary controls it, whichever one Actuation drives. A problem on either tab stops the
  graphs, and says so.

The graphs are worked out the first time the tab is shown - a few seconds' work - and again
when the plate changes. The two graphs stand one above the other, as the thesis prints them:

- **Modal Radiation Efficiencies** (Figure 7.1) - how well each of the plate's first five modes
  radiates sound, against k₀L<sub>x</sub>, the plate's length in acoustic wavenumbers. Each mode
  is named (m,n) by its half-waves along x and y. Modes with a volume displacement - (1,1),
  (3,1) - rise as (k₀L<sub>x</sub>)², like monopoles; (2,1) and (1,2) rise as
  (k₀L<sub>x</sub>)⁴ and (2,2) as (k₀L<sub>x</sub>)⁶. Where they cross, near
  k₀L<sub>x</sub> = 2.5 - about 270 Hz here - is about where volume displacement control stops
  working well.
- **Radiated Power Before and After Control** (Figure 7.2) - the power the plate radiates into
  the half-space above it, with the primary alone and with the secondary at the voltage that
  cancels the volume displacement. The cursor reads both powers and the reduction in dB.

The status line lists the modes drawn and their frequencies.

How this differs from the thesis:

- Figure 7.1's modes are the bare plate's, without its actuators. Table 5.3's actuators sit
  off the plate's middle, so with them the (3,1) and (2,2) modes - 2.5 Hz apart - mix, and
  (2,2) would radiate like a monopole. The thesis's figure shows them unmixed.
- The thesis works the power out from Berry's series in k₀ of 12 terms (eq. 7.1); the app
  integrates the far field over the half-space, which needs no truncation. Up to 500 Hz the
  two agree, and the result is Figure 7.2's: about 20 dB less power off resonance below
  200 Hz, more than 50 dB at the (1,1) mode, little above 200 Hz, and a rise near 465 Hz where
  the secondary actuator lacks the authority to cancel the volume displacement.
- The thesis does not say which air it used; air at 20 °C is taken (1.21 kg/m³, 343 m/s).

### Structure Views

**Plate > Active Control > Structure Views** is section 7.5: the plate at one frequency, before
control and with the secondary actuator cancelling its volume displacement, as Beam > Active
Control > Side View shows the beam.

| Input | What it is |
|-------|------------|
| Plate | **Table 5.3, Clamped** - section 7.5's plate, 12 × 12 terms - or **As on Configuration and Actuation**, with the terms on Actuation |
| Frequency | Where it is worked out, 1 to 2000 Hz |
| Thesis Example | One of section 7.5's frequencies: sets Table 5.3's plate and that frequency |

The thesis shows the model's results at 125, 140, 165, 246, 275, 322, 375 and 419 Hz (Figures 7.16
to 7.23) and its measurements at 125, 139, 165, 246, 275, 320, 375 and 425 Hz (Figures 7.24 to
7.31) - the three resonances fall a little apart, as the model's natural frequencies differ from
the plate's. **Thesis Example** lists them all. The app has no measurements: at a measured
figure's frequency it shows the model's result, to set beside the thesis's measurement.

What is shown, as in the thesis:

- **The table** - the mean square velocity (dB re 1 m²/s²), the volume displacement (dB re 1 m³;
  the thesis's tables call it volume velocity) and the pseudo-power radiated over the half plane
  x = 0 (equations 7.6 and 7.7), before control, after it and the difference. After control the
  volume displacement is −∞: control cancels it exactly.
- **Pressure in the Plane x = 0** - the sound pressure level (dB re 20 µPa) over a half circle
  across the plate's width, from θ = −90° to 90° about the normal, the plate between two infinite
  baffles. Before control at low frequency the plate radiates the same everywhere, like a
  monopole; after it, two lobes with nothing along the normal. The cursor reads both levels at
  any angle.
- **Transverse Displacement Before Control** and **After Control** - the plate seen from the
  front, x along its length from the left and y up its width, as the primary's voltage peaks.
  Bands deepen toward the tabs' colour below zero and toward orange above it; the band about zero
  - nodal lines, clamped edges - is the page's colour. Each map has its own scale, to its right.
  The actuators are dashed: P the primary, S the secondary. The cursor reads the displacement at
  any point.

How this differs from the thesis:

- The thesis gives neither its microphones' distance from the plate nor how it normalizes the
  pseudo-power. The pressure is worked out at 1.2 m, the beam's distance, and the pseudo-power so
  that a pressure the same at every angle gives its own level. The levels therefore differ from
  the thesis's, but the reductions agree: at 125 Hz, 4.8 dB less mean square velocity (thesis
  5.5) and 23.5 dB less pseudo-power (24.4); at 165 Hz, 1.9 and 13.6 dB (1.5 and 12.6).
- The thesis draws its maps in grey with a label on each contour; here they are in colour, with a
  scale beside each.

## Light and dark

The app follows the Windows light / dark setting. To choose for this app alone, use
**Help > Theme** and pick **Light** or **Dark**; **Use System Theme** hands the choice back to
Windows. The choice is remembered the next time the app starts.

## Picking up where you left off

When you close the app it remembers where its window was, how big it was (or that it was
maximised), and which tab was open in every row of tabs. The next time it opens, it comes back
the same way. Each structure keeps its own choice, so if you left Beam on Actuation and then
switched to Plate, Beam is still on Actuation when you go back to it.

If the window was last on a monitor that is no longer connected, it opens on one that is.

## Messages

The line at the bottom of the window says what the app is doing. When something fails, a box
opens with the whole explanation, which can be selected and copied.

## Menus

| Menu item | What it does |
|-----------|--------------|
| File > New, Open, Save | Nothing yet. They are placeholders until the app has something to save |
| File > Exit (Ctrl+Q) | Closes the app |
| Help > Theme | Light, dark, or the Windows setting |
| Help > User Manual (F1) | Opens this page |
| Help > About | Version and credits |
