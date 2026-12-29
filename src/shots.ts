// Single source of truth: the mockup, content/shots.md and the budget check all read this file.

export type Look = 'recon' | 'linen' | 'sea' | 'mix';
export type Renderer = 'blender' | 'three' | 'photo';
export type Claim = [value: string, source: string];
export interface Dispute { q: string; a: Claim[] }
export interface Shot {
  id: string;
  ch: number;
  look: Look;
  by: Renderer;
  /** frames of movement; the frame then holds still while text is read */
  f: number;
  /** frames in the seamless loop that plays while this shot is held: 30 at 24 a second from Blender, 24 at 8 a second from three.js */
  lp?: number;
  /** Blender frames actually rendered, when the movement is made in 2D from fewer */
  rf?: number;
  /** extra Blender frames when a shot mixes renderers */
  fb?: number;
  kind?: 'transition';
  h: string;
  t: string;
  deep?: string;
  disputes?: Dispute[];
  note?: string;
  exaggerated?: boolean;
  from: string;
  to: string;
  moves: string;
  src: string;
}

export const CHAPTERS = [
  '', 'The mystery', 'The era', 'The maker', 'The idea', 'The build', 'The machine',
  'The flaws', 'The fall', 'The successors', 'The legacy', 'Inspect',
];

const W = 'Wikipedia', OMP = 'Old Machine Press', M = 'Mustard';
const MOVED = 'Shown with its two cruise engines on the tail. By 1979 they had been moved to a mast above the cockpit.';

export const SHOTS: Shot[] = [
  // 1 ------------------------------------------------------------------
  {
    id: '1.1', ch: 1, look: 'recon', by: 'blender', f: 55,
    h: 'Found from orbit',
    t: 'In August 1967, American intelligence found a shape in satellite images of the Soviet coast that fitted no category. It had wings, so it might be an aircraft. It also had the hull of a ship, and it was larger than any aircraft in the world. It was sitting at a dock near the town of Kaspiysk.',
    from: 'Straight down from orbit, coast only, almost unreadable', to: 'Straight down, craft fills the right two thirds',
    moves: 'Long descent. Blocks of grain resolve into a coastline and a harbour town, then piers and floating docks, then wings.', src: 'OMP, W',
  },
  {
    id: '1.2', ch: 1, look: 'recon', by: 'photo', f: 0,
    h: 'This is the real photograph',
    t: 'A KH-8 reconnaissance satellite took it on 19 March 1968. The nose points right. Behind it are the engines, then two bright, broad wings, then the tail. One half of the tail is darker than the other because both halves slope upward, so each one catches the sun at a different angle.',
    from: 'Same framing as 1.1', to: 'Holds',
    moves: 'The rendered frame gives way to the real satellite photo, turned so the craft lands in exactly the same place.', src: 'NRO, W',
    note: 'Photo: National Reconnaissance Office, public domain. Rotated and cropped.',
  },
  {
    id: '1.3', ch: 1, look: 'recon', by: 'blender', f: 30, rf: 1,
    h: 'Two letters to go on',
    t: 'Analysts knew the machine by the letters KM and could not work out what it was for. The CIA began calling it the Kaspian Monster, which drifted into Caspian Sea Monster. The real name was duller. KM stood for Korabl Maket, Russian for ship prototype.',
    disputes: [{ q: 'How long was it?', a: [['92 m', W], ['97.4 m', OMP]] }],
    from: 'Straight down, full craft', to: 'Straight down, slightly closer',
    moves: 'Measuring marks close in on the nose, tail and wingtips.', src: 'OMP, W',
  },
  // 2 ------------------------------------------------------------------
  {
    id: '2.1', ch: 2, look: 'recon', by: 'blender', f: 30, lp: 30,
    h: 'Ships that jump over bridges',
    t: 'In the 1960s Nikita Khrushchev is said to have boasted that the Soviet Union had ships that could jump over bridges. Western leaders did not know what he meant. He had been shown a small test craft that rose off the water on a cushion of air, and he had lent his support to something far larger.',
    from: 'Low over the water, empty horizon', to: 'Same position, long lens',
    moves: 'A dark shape crosses the horizon from left to right, too low to be an aircraft and too fast to be a ship.', src: 'M, OMP',
  },
  {
    id: '2.2', ch: 2, look: 'recon', by: 'blender', f: 30, rf: 0,
    h: 'Five numbers, one machine',
    t: 'The KM wore at least five different numbers during its life: 01, 02, 04, 07 and 08. Some sources say each one marked a stage of testing. Others say they were meant to make a single craft look like several. The navy owned it, air force test pilots flew it, and the shipbuilding ministry ran the work.',
    from: 'Five satellite prints scattered unevenly, each with its number in the corner', to: 'One pass, straight down, craft in the home position',
    moves: 'Five prints of the same dock drop onto a dark table at odd angles, then slide together until they are one machine.', src: 'OMP, W',
  },
  {
    id: 'T2-3', ch: 3, look: 'mix', by: 'three', f: 20, kind: 'transition',
    h: 'The maker', t: '',
    from: 'Straight down, home position', to: 'Same',
    moves: 'Craft does not move. A pen traces the outline over the photograph while the grain clears to drafting linen.', src: '',
  },
  // 3 ------------------------------------------------------------------
  {
    id: '3.1', ch: 3, look: 'linen', by: 'three', f: 45, lp: 24,
    h: 'Alexeyev made boats stand up',
    t: 'Rostislav Alexeyev qualified as a shipbuilding engineer in 1941 with a thesis on hydrofoils, which are boats with small wings under the hull. At speed the wings lift the hull clear of the water, and most of the drag goes with it. In 1957 his first Raketa carried 30 passengers from Gorky to Kazan, 420 km, in seven hours.',
    from: 'Side elevation at the waterline', to: 'Same, slightly lower',
    moves: 'The Raketa gathers speed and climbs onto its foils. The sheet gains depth as the hull lifts.', src: 'W, OMP',
  },
  {
    id: '3.2', ch: 3, look: 'linen', by: 'three', f: 55, lp: 24,
    h: 'Then the water starts to boil',
    t: 'Push a wing through water fast enough and the pressure above it drops so far that the water turns to vapour. Bubbles form and collapse, and the smooth lift breaks up. This is cavitation. It arrives at roughly 60 knots, about 110 km/h, and it still limits hydrofoils today. More power does not get you past it.',
    deep: 'Water boils when its vapour pressure exceeds the pressure around it. Heat is one way to get there. Suction is another. The top of a fast foil pulls so hard on the water that it boils cold, and the collapsing bubbles also hammer the metal.',
    from: 'Raketa side elevation', to: 'Section through one foil, very close',
    moves: 'Dive below the surface to the foil. Bubbles spread back along its upper face as the speed climbs.', src: 'W, M',
    exaggerated: true,
  },
  {
    id: '3.3', ch: 3, look: 'linen', by: 'three', f: 40, lp: 24,
    h: 'He took the wing out of the water',
    t: 'Alexeyev kept the wing and changed what it flew through. Above the surface there is no water to boil, so the speed limit goes away. Air is about 800 times thinner than water, so the wing has to be far bigger. It also has to stay very low, for a reason pilots had already noticed.',
    from: 'Foil section, below the waterline', to: 'Wing section, just above the waterline',
    moves: 'The camera and the foil rise together through the surface. The foil grows into a broad wing as it breaks out.', src: 'M, OMP',
  },
  // 4 ------------------------------------------------------------------
  {
    id: '4.1', ch: 4, look: 'linen', by: 'three', f: 50, lp: 24,
    h: 'Every wing leaks at the tips',
    t: 'Air under a wing is at higher pressure than the air above it. At each tip it spills around the end and rolls up into a spinning trail called a vortex. Making those two whirlpools takes energy, and the aircraft pays for it as drag. Long, thin wings waste less, which is why gliders look the way they do.',
    from: 'Behind the wing, high above the sea', to: 'Behind the wing, closer',
    moves: 'Coloured air streams wrap around both tips and curl away behind.', src: 'W',
  },
  {
    id: '4.2', ch: 4, look: 'linen', by: 'three', f: 80, lp: 24,
    h: 'Close to the surface, the leak shuts',
    t: 'Fly the same wing lower, until it is only a few metres above the water. The surface stops the vortices from spreading, so drag falls. Air also packs into the gap and the pressure under the wing rises. The same wing now gives more lift for less effort. Pilots feel this just before landing, when an aircraft seems to float. It is called ground effect.',
    deep: 'Two things happen at once. The surface weakens the downwash behind the wing, which cuts the drag caused by making lift. Air is also slowed and squeezed in the gap, which engineers call ram pressure. The closer the trailing edge is to the surface, the stronger the second effect becomes.',
    from: 'Behind the wing, flying 60 m above the water', to: 'Behind the same wing, flying a few metres above the water',
    moves: 'Camera and wing descend together and the wing stays the same size. The vortices flatten and slide outward, and the space under the wing fills with colour.', src: 'W, OMP',
    exaggerated: true,
  },
  {
    id: '4.3', ch: 4, look: 'linen', by: 'three', f: 50, lp: 24,
    h: 'The case for building a giant',
    t: 'What matters is height compared with the depth of the wing from front to back, which is called the chord. A deeper wing can fly higher and keep its cushion. The KM’s wing averaged about 17.6 m deep, so it could run several metres above the waves. A model with a one metre wing would have to skim within centimetres.',
    disputes: [{ q: 'How high did it fly?', a: [['5 to 10 m', `${W}, text`], ['4 to 14 m', `${OMP}; ${W}, table`]] }],
    from: 'Side section, small wing', to: 'Side section, KM wing',
    moves: 'A model wing scales up to the KM’s. Its working height scales with it.', src: 'W (chord is wing area divided by span)',
  },
  // 5 ------------------------------------------------------------------
  {
    id: '5.1a', ch: 5, look: 'linen', by: 'three', f: 30,
    h: 'SM-1, the first try',
    t: 'Alexeyev started with test craft that carried people. The SM-1 flew on 22 July 1961. It was 20 m long and weighed 2.8 tonnes, with three open cockpits in a line and a single jet on struts behind them. It rode on two sets of wings, one amidships and one at the tail. Later craft dropped that layout.',
    from: 'A blank drawing sheet ruled in metres', to: 'SM-1 from the side and from above, with a person for scale',
    moves: 'The craft is drawn from nose to tail, first from the side and then from above.', src: 'OMP, AR',
    note: 'Length and span are published figures. The shape is traced from a drawing and photographs. That drawing shows a narrower wing than the published 10.3 m.',
  },
  {
    id: '5.1b', ch: 5, look: 'linen', by: 'three', f: 30,
    h: 'SM-2, the layout that lasted',
    t: 'The SM-2 was finished in March 1962. It was as long as the SM-1 but looked quite different. It had one broad wing and a high tail, and a jet in the nose blew air under the wing to build the cushion early. Khrushchev was shown this craft and gave the work his support. The KM kept the same plan.',
    from: 'A blank drawing sheet ruled in metres', to: 'SM-2 from the side and from above, with a person for scale',
    moves: 'The craft is drawn from nose to tail, first from the side and then from above.', src: 'OMP, AR',
    note: 'Length and span are published figures. The shape is traced from a drawing and photographs.',
  },
  {
    id: '5.1c', ch: 5, look: 'linen', by: 'three', f: 30,
    h: 'SM-5, the small KM',
    t: 'The SM-5 was built in late 1963 to test the shape of the KM. It was 18 m long, a little shorter than the two before it, and at 7.3 tonnes more than twice as heavy. On 24 August 1964 a strong wind lifted it. The pilot added power, the craft stalled, and both men aboard were killed.',
    from: 'A blank drawing sheet ruled in metres', to: 'SM-5 from the side and from above, with a person for scale',
    moves: 'The craft is drawn from nose to tail, first from the side and then from above.', src: 'OMP',
    disputes: [{ q: 'What scale was it?', a: [['A quarter of the KM', OMP], ['Nearer a fifth, going by its 18 m length', 'own calculation']] }],
    note: 'Length and span are published figures. The shape is traced from one photograph, so the underside and the top view are partly our estimate.',
  },
  {
    id: '5.1d', ch: 5, look: 'linen', by: 'three', f: 35, lp: 24,
    h: 'Side by side',
    t: 'Here are all three on one waterline, drawn at the same scale. The first two were both 20 m long and the SM-5 was 18 m. The person standing at the left is 1.8 m tall. Parked end to end, two city buses would be longer than any of them.',
    from: 'SM-5, close', to: 'Side elevation, SM-1, SM-2 and SM-5 on one waterline',
    moves: 'The view pulls back from the last drawing until all three fit. Nothing changes size against anything else.', src: 'OMP, AR',
  },
  {
    id: '5.2', ch: 5, look: 'linen', by: 'three', f: 60, lp: 24,
    h: 'Then straight to full size',
    t: 'This is the KM at that same scale. The navy had ordered it in 1963, and the SM-5’s first results were so good that the team skipped the step in between. It was built at the Krasnoye Sormovo shipyard in Gorky, could weigh 544 tonnes, and stayed the heaviest aircraft in the world until 1988.',
    from: 'The three test craft on one waterline', to: 'The same three with the KM ahead of them, all at one scale',
    moves: 'Keep pulling back. The three small craft shrink together while the KM is drawn from nose to tail beside them.', src: 'OMP, W',
  },
  {
    id: '5.3', ch: 5, look: 'linen', by: 'three', f: 70, lp: 24,
    h: 'Down the Volga in the dark',
    t: 'The KM was launched on 22 June 1966 and towed down the Volga to the Caspian, a trip of almost a month. Its wings were taken off, the hull was covered, and it moved only at night. At Kaspiysk it was put back together. When trials began that October, another man was listed as the pilot. Alexeyev was actually at the controls.',
    disputes: [{ q: 'When did it first fly?', a: [['16 October 1966', W], ['14 August 1967, after planing trials', OMP]] }],
    from: 'The KM at the scale of the last drawing', to: 'River level at night, a tug pulling the covered hull',
    moves: 'The wings come off, a cover drops over the hull and the linen darkens to night. A river tug takes up the line and the banks slide by.', src: 'OMP, W, RW',
    note: 'The tug is a typical river tug of the period, drawn to scale. We found no record of which vessel did the job.',
  },
  {
    id: 'T5-6', ch: 6, look: 'mix', by: 'three', f: 30, fb: 14, kind: 'transition',
    h: 'The machine', t: '',
    from: 'River level at the end of the tow', to: 'Same',
    moves: 'The view closes in on the hull until it lies in the home position. Wings return, then metal, paint and sea rise through the drawing from the waterline up.', src: '',
  },
  // 6 ------------------------------------------------------------------
  {
    id: '6.1', ch: 6, look: 'sea', by: 'blender', f: 80, lp: 30,
    h: 'The wing rides on trapped air',
    t: 'Look in under the wing from ahead. It is 37.6 m from tip to tip and about half as deep as it is wide. Air rushes in faster than it can leave, so it piles up between metal and water and pushes back. Fully loaded there are 544 tonnes to hold up, with a few metres of air beneath.',
    deep: 'The wing has an aspect ratio of about 2, against 9 or 10 for a modern airliner. That would be a poor wing at altitude. Near the surface the water does the job that extra span would otherwise do, so a short, deep wing works and is easier to build strong.',
    from: 'Side view, home position, where the drawing left it', to: 'Front quarter, low, close under the near wing',
    moves: 'Swing round to the front quarter and drop in under the wing. The near float turns to glass so the pressure behind it shows.', src: 'W, OMP',
    exaggerated: true,
  },
  {
    id: '6.2', ch: 6, look: 'sea', by: 'blender', f: 65, lp: 30,
    h: 'Eight engines make the wind',
    t: 'The cushion needs speed, and at rest there is none. So the KM brought its own wind. Eight jets sit ahead of the wing, four on each side. For take-off their nozzles tilt down and drive the exhaust beneath it, so pressure builds while the hull is still slow. Once it flies, the nozzles straighten out.',
    disputes: [{ q: 'Which engine was it?', a: [['Dobrynin RD-7', `${W}, text`], ['Dobrynin VD-7', `${OMP}; ${W}, table`]] }],
    from: 'Where 6.1 ended, under the wing', to: 'Front quarter, close on the engine row',
    moves: 'Slide forward along the wing to the engines. Nozzles tilt and the exhaust sheets back under the wing. As all eight reach full power the craft surges ahead and the camera falls back.', src: 'OMP, M',
  },
  {
    id: '6.3', ch: 6, look: 'sea', by: 'blender', f: 80, lp: 30,
    h: 'Floats close off the sides',
    t: 'A flat plate caps each wingtip and reaches down toward the water, ending in a float. The plates slow the air that tries to escape sideways, so more of the cushion stays put. At rest the watertight wings and floats keep the craft steady. In tests it made sharp turns with the inside float touching the sea.',
    from: 'Where 6.2 ended, at the engines', to: 'Rear quarter, close on the near float',
    moves: 'Ride the exhaust back under the wing and out to the wingtip, turning to look forward. Escaping air meets the plate and turns back.', src: 'OMP',
  },
  {
    id: '6.4', ch: 6, look: 'sea', by: 'blender', f: 80, lp: 30,
    h: 'A ship until the last second',
    t: 'Below the waterline the KM is a flying boat. A step cut across the bottom of the hull lets air in behind it as speed builds, which breaks the water’s grip and lets the hull ride up and leave. The first trials showed the hull was not stiff enough for this, and it had to be strengthened.',
    deep: 'Water clings to a smooth curved surface and pulls it down. A step gives the flow a sharp edge to break away from. Behind it the hull runs dry, so the wetted area and the drag both drop at the moment the craft most needs it.',
    from: 'Where 6.3 ended, at the float', to: 'Rear quarter, close on the step',
    moves: 'Move in along the trailing edge to the hull. The craft settles, then lifts, sheds water and breaks clear behind the step.', src: 'OMP',
  },
  {
    id: '6.5', ch: 6, look: 'sea', by: 'blender', f: 90, lp: 30,
    h: 'The tail holds the nose down',
    t: 'In ground effect the lift shifts along the wing as the craft rises and pitches, and the nose tries to follow. The stabiliser has to correct it constantly, so it is enormous: 37 m across, almost as wide as the main wing. It stands on top of the fin, about 22 m up. At the bottom, the rudder reaches into the water to steer at low speed.',
    deep: 'Close to the surface, the centre of lift moves when height changes as well as when pitch changes. An ordinary aircraft only has to deal with the second. Putting a large tail high up, away from the wing’s wake and the surface, gives it steady air to work with.',
    from: 'Where 6.4 ended, at the step', to: 'Behind the tail, level with the stabiliser, 22 m up',
    moves: 'Run aft along the keel to the rudder, then climb from the water to the tip of the tail.', src: 'W, OMP, M',
  },
  {
    id: '6.6', ch: 6, look: 'sea', by: 'blender', f: 95, lp: 30,
    h: 'Ten to leave, two to stay',
    t: 'Once the craft is flying, drag falls away and most of its power is no longer needed. The front eight shut down. The pair on the tail keep it moving at a cruising speed of 430 km/h. They sit on either side of the fin, well behind the wing. By 1979 they had been moved again, to a mast above the cockpit, with covers to keep the spray out.',
    disputes: [{ q: 'How fast could it go?', a: [['500 km/h in service', `${W}, ${OMP}`], ['650 km/h reached once', W], ['740 km/h', `some claims, reported by ${W}`]] }],
    from: 'Where 6.5 ended, behind the tail', to: 'Far side, rear quarter, close on the tail engines with the front eight beyond',
    moves: 'Cross over behind the tail to the far side in level flight and settle beside the fin. Far ahead eight exhausts fade. Close to the lens two keep burning.', src: 'OMP, W',
  },
  {
    id: '6.7', ch: 6, look: 'sea', by: 'blender', f: 110, lp: 30,
    h: 'Twice as long as an airliner',
    t: 'Put people beside it and the size makes sense. The long-range airliner of its day was the Boeing 707-320, 46.6 m long and about 140 tonnes fully loaded. The KM was twice as long and could weigh more than three times as much. Its wings were the odd part. They reached 37.6 m, less than the airliner’s 43.4 m.',
    disputes: [{ q: 'Who could it carry?', a: [['5 crew and 50 people', W], ['3 crew and up to 900 troops', OMP]] }],
    from: 'Where 6.6 ended, beside the tail engines', to: 'Front quarter, whole craft with a 707 beside it',
    moves: 'Fly forward along the spine, round the nose, head-on past the cockpit, and back to the side we started on. Then the only pull-back of the chapter, until people on the wing are specks and a 707 flies in alongside.', src: 'W, OMP',
    note: 'Boeing 707 model by M. Kraus for FlightGear, changed by us. GPL version 3 or later.',
  },
  // 7 ------------------------------------------------------------------
  {
    id: '7.1', ch: 7, look: 'sea', by: 'blender', f: 70, lp: 30,
    h: 'It needed a calm sea',
    t: 'An air cushion wants a flat floor. As the sea builds, crests reach up into the gap and troughs let the air spill out. Lift comes in lurches, then the hull starts to hit the tops of the waves. Sources do not agree on how much the KM could take. Mustard points out that every picture of it shows calm water.',
    disputes: [{ q: 'What waves could it handle?', a: [['1.2 m', `${W}, table`], ['“supposedly” 1.5 m', M], ['3.5 m', OMP]] }],
    from: 'Side view, home position, flat water', to: 'Same position, heavy sea',
    moves: 'The camera stays put and the sea does the work. Swell grows, the cushion tears, the hull hits a crest.', src: 'M, W, OMP',
    exaggerated: true,
  },
  {
    id: '7.2', ch: 7, look: 'sea', by: 'blender', f: 168, lp: 60,
    h: 'Lift the nose and the floor is gone',
    t: 'When the nose comes up, the craft climbs. A few metres higher it leaves ground effect, the extra lift disappears and it stalls. In 1964 a strong wind lifted the SM-5. The pilot added power, it rose and stalled, and both men aboard were killed. In 1980 the KM itself was lost after its nose was pulled too high on take-off.',
    from: 'Side view, level flight', to: 'On the water, right in front of the nose',
    moves: 'Nose rises, the craft climbs out of the coloured cushion and hangs. The camera swings round to the water ahead. The craft dives in, ploughs up to the lens, stops and floats.', src: 'OMP',
    exaggerated: true,
  },
  {
    id: '7.3', ch: 7, look: 'sea', by: 'blender', f: 65,
    h: 'It could not swerve',
    t: 'An aircraft turns by banking. Bank an ekranoplan too far and a wingtip goes into the sea, so it has to turn wide. At 430 km/h and 10 degrees of bank, our own sum puts a U-turn at about 16.5 km across. Manhattan is 21.6 km long. Mustard describes spotters posted along the route to warn of ships and obstacles.',
    deep: 'This is our estimate, not a published figure. Turn radius is speed squared, divided by gravity times the tangent of the bank angle. At 430 km/h and 10 degrees that gives about 8.2 km. At that angle the lower wingtip has already dropped 3.3 m, and one source puts the lowest flying height at 4 m.',
    disputes: [{ q: 'How well did it turn?', a: [['Needed enormous distances', M], ['Made sharp turns, inside float touching the water', OMP]] }],
    from: 'Straight down, craft at the home position', to: 'Straight down, from about 25 km up',
    moves: 'Pull up past a ship ahead until the craft is a dot. The turn unrolls beside Manhattan, drawn at the same scale.', src: 'M, OMP, W, own calculation',
    exaggerated: true,
  },
  {
    id: '7.4', ch: 7, look: 'sea', by: 'blender', f: 130,
    h: 'Ten engines breathing salt water',
    t: 'One grain of salt floats on the sea as the KM comes in. Spray throws it up, an intake drags it in, and it sticks to a spinning compressor blade, where it starts to eat the metal. A 1969 NASA report measured salt left on the compressor blades of flight engines. In the first KM trials, engines were also damaged by swallowed water. Intake covers came later, but salt stayed a constant threat.',
    from: 'At the water, head-on. A grain of salt in focus, the craft far off and blurred', to: 'Riding on one compressor blade, with rust on the blades around it',
    moves: 'One take, no cuts. The craft comes straight at the lens and sharpens as it nears. Spray throws the grain up, an intake pulls it in, and it lands on a spinning blade. The camera locks to that blade while rust spreads from the grain, then breaks out on the blades on either side.', src: 'NASA TN D-4999, OMP, M',
    exaggerated: true,
  },
  {
    id: '7.5', ch: 7, look: 'sea', by: 'blender', f: 65, lp: 30,
    h: 'Eight engines, only for take-off',
    t: 'Water holds on hard. Breaking free took all ten engines, about 1,275 kN of thrust between them. In cruise two were enough, and the other eight came along as weight and drag. Once up, the machine was efficient. Getting up was the expensive part, and it had to happen at the start of every trip.',
    from: 'Low rear quarter, hull deep in the water', to: 'Same quarter, craft clear and drawing away',
    moves: 'Ten jets at full power drag the hull out of a wall of spray, and for a moment the camera is left behind. Then eight go dark and the noise drops.', src: 'OMP, W (thrust is ten times 127.5 kN)',
  },
  {
    id: '7.6', ch: 7, look: 'sea', by: 'blender', f: 65, lp: 30,
    h: 'It could not go over',
    t: 'An airliner climbs above bad weather. The KM’s wings carried it only near the surface, so a storm, an island or a line of cliffs closed the route. It did once cross a low, flat island for about 2 km, by mistake. Flat ground works as well as water. Height is what it could not manage.',
    from: 'Behind the craft, clear horizon', to: 'Behind the craft, island and storm filling the view',
    moves: 'An island and a storm front grow ahead. A ceiling line shows how little height there is to use.', src: 'OMP, W',
  },
  {
    id: 'T7-8', ch: 8, look: 'mix', by: 'three', f: 30, fb: 8, kind: 'transition',
    h: 'The fall', t: '',
    from: 'Side view, home position', to: 'Same',
    moves: 'Craft does not move. Colour drains out through the waterline and leaves a stamped, grainy drawing.', src: '',
  },
  // 8 ------------------------------------------------------------------
  {
    id: '8.1', ch: 8, look: 'mix', by: 'three', f: 30,
    h: 'His name comes off the drawing',
    t: 'By the time the KM was ready, Khrushchev was gone and Leonid Brezhnev had little interest in giant experiments. In 1968 Alexeyev lost the directorship of his bureau. In 1975 he was demoted again, by one account to ordinary employee. The man who designed the largest aircraft in the world was no longer in charge of the next one.',
    disputes: [{ q: 'Why was he demoted in 1975?', a: [['Impatience with bureaucracy', M], ['Blamed for the Orlyonok accident', OMP], ['Removed as chief designer in January 1980 instead', W]] }],
    from: 'Side elevation with the title block', to: 'Close on the title block',
    moves: 'Push in on the box where a drawing carries its designer’s name. The entry is struck through twice.', src: 'M, OMP, W',
  },
  {
    id: '8.2', ch: 8, look: 'mix', by: 'three', f: 0,
    h: '9 February 1980',
    t: 'On 14 January 1980 Alexeyev was hurt testing a new ekranoplan meant to be shown at the Moscow Olympics. It lost lift and hit the water at speed. He went into hospital three days later and had two operations. He died on 9 February, aged 63. His work stayed largely unknown to the public until the Soviet Union ended.',
    from: 'Title block, still', to: 'Holds',
    moves: 'Nothing moves. The sheet is empty except for the waterline.', src: 'W, M',
  },
  {
    id: '8.3', ch: 8, look: 'sea', by: 'blender', f: 160, lp: 60,
    h: 'The KM goes ten months later',
    t: 'In December 1980 the KM’s nose was pulled too high on take-off, and power was cut when it should have been added. It stalled, rolled left and hit the water. The crew escaped unharmed. The craft is said to have floated for about a week before it went down. Nobody raised it.',
    from: 'Side elevation, nose high', to: 'On the water, right in front of the nose',
    moves: 'The camera comes round to the water ahead of the craft. It dives in, ploughs up to the lens, stops, and stays there floating while the days are counted.', src: 'OMP, W',
    note: MOVED,
  },
  {
    id: 'T8-9', ch: 9, look: 'mix', by: 'three', f: 20, kind: 'transition',
    h: 'The successors', t: '',
    from: 'Side elevation, home position', to: 'Same',
    moves: 'Stamps and grain lift off. A clean drawing of the Orlyonok is left where the KM was.', src: '',
  },
  // 9 ------------------------------------------------------------------
  {
    id: '9.1', ch: 9, look: 'linen', by: 'three', f: 40, lp: 24,
    h: 'The Orlyonok could walk ashore',
    t: 'Alexeyev’s next design was smaller and more useful. The Orlyonok, or Eaglet, was 58.1 m long. It rolled up beaches on wheels and swung its whole nose sideways so vehicles could drive out. Two jets in the nose helped it take off, and one large propeller on the tail kept it cruising. Three entered service with the Soviet Navy.',
    disputes: [{ q: 'How many troops?', a: [['About 150', M], ['250', OMP]] }],
    from: 'Side elevation', to: 'Front quarter, nose open',
    moves: 'The nose hinges open and a ramp unfolds onto the beach.', src: 'OMP, M',
  },
  {
    id: '9.2', ch: 9, look: 'linen', by: 'three', f: 50, lp: 24,
    h: 'The day the tail came off',
    t: 'In 1975 the prototype landed in rough water and its tail broke away, taking the rear of the hull with it. Alexeyev was aboard. He took the controls, ran the nose engines at full power to hold the open end above the waves, and brought it back to base. The authorities blamed him for the accident.',
    disputes: [{ q: 'Why did it break?', a: [['Unseen damage from an earlier grounding', OMP], ['A weak hull alloy', W]] }],
    from: 'Side elevation, landing', to: 'Same, running home without a tail',
    moves: 'The rear hull separates and falls behind. The nose rises on its jets and the craft keeps going.', src: 'OMP, W',
  },
  {
    id: '9.3', ch: 9, look: 'linen', by: 'three', f: 50, lp: 24,
    h: 'The Lun was the last',
    t: 'The Lun took the KM’s layout into navy service in 1987. It was 73.8 m long and 44 m across, with all eight engines at the front. Eight craft were planned and one was finished. In 2020 it was towed from Kaspiysk to a beach near Derbent. By late 2025 it was being restored there as a museum exhibit.',
    disputes: [{ q: 'What seas could it handle?', a: [['Not even mildly rough ones', W], ['Waves up to 2.5 m', 'CNN, quoted by MiGFlug']] }],
    from: 'Side elevation, being drawn', to: 'Front quarter, whole craft',
    moves: 'The craft is drawn from nose to tail, then the view walks round to the front quarter.', src: 'W, MF',
    note: 'The six tubes on its back are missile launchers. The Lun was armed. The KM never was.',
  },
  // 10 -----------------------------------------------------------------
  {
    id: '10.1', ch: 10, look: 'linen', by: 'three', f: 30,
    h: 'Someone else had the idea',
    t: 'Alexander Lippisch, a German engineer born in 1894, designed early delta-wing gliders and the Me 163 rocket fighter. After the war he worked in the United States. His small X-112 flew just above the water in 1963, and two larger craft followed in Germany, the X-113 and the X-114. He died in 1976.',
    from: 'A blank drawing sheet ruled in metres', to: 'X-112 from the side and from above, with a person for scale',
    moves: 'The X-112 is drawn from nose to tail, first from the side and then from above.', src: 'W',
  },
  {
    id: '10.2', ch: 10, look: 'linen', by: 'three', f: 55,
    h: 'Thirty seconds in Rhode Island',
    t: 'On 2 September 2026, REGENT’s Viceroy flew with people aboard for the first time. It covered 596 m at a height of 10 m in about half a minute. It is electric, with twelve propellers and room planned for 12 passengers. It climbs onto hydrofoils before it flies, a later answer to the take-off problem the KM met with eight jets.',
    from: 'Close on the Viceroy at the start of its flight', to: 'The full 596 m track, with the KM at the same scale',
    moves: 'The view pulls back as the craft flies, so the whole flight fits. Everything stays at true scale.', src: 'MF, CW, AW',
  },
  {
    id: '10.3', ch: 10, look: 'linen', by: 'three', f: 20, lp: 24,
    h: 'What is still unsolved',
    t: 'Open ocean is still rough. DARPA’s Liberty Lifter aimed to build a large seaplane that could handle it. The agency ended the programme in June 2025 without building a demonstrator, though it said simulations and material tests showed the idea works. The questions the KM raised about waves, take-off and stability are still open at that size.',
    from: 'Empty waterline', to: 'KM side elevation, home position',
    moves: 'The sea grows under an empty sheet, then the KM is drawn back in above it.', src: 'DN, W',
  },
  {
    id: 'T10-11', ch: 11, look: 'mix', by: 'three', f: 20, fb: 0, kind: 'transition',
    h: 'Now take it apart', t: '',
    from: 'Side elevation, home position', to: 'Same, first frame of the Inspect spin',
    moves: 'Craft does not move. The drawing fills with metal, paint and sea again, and the controls appear.', src: '',
  },
];

/** Inspect mode is not scrubbed by scroll, so its frames are listed apart. */
export const INSPECT_SETS = [
  { id: '11.a', what: 'Turn the craft', f: 1, how: 'Live 3D, the only live 3D on the site. Loads only when Inspect is reached. The one Blender still is the picture shown before it loads or where 3D is unavailable. Dropped if it looks noticeably worse than the rendered shots' },
  { id: '11.b', what: 'Part close-ups', f: 0, how: 'Same live model, camera flies to the part' },
  { id: '11.c', what: 'Raise the sea', f: 90, how: 'One fixed view. 5 wave heights, each an 18-frame loop. The slider blends between heights' },
];

export const PARTS: Record<string, { name: string; t: string }> = {
  hull: { name: 'Hull', t: 'A stepped flying-boat hull, 92 m long by most accounts. It had to be stiffened after the first trials.' },
  wings: { name: 'Wings', t: '37.6 m from tip to tip and about 17.6 m deep. Short, broad and built to trap air.' },
  flaps: { name: 'Flaps', t: 'Two large flaps on each wing. Lowered, they close the back of the air cushion.' },
  floats: { name: 'Floats', t: 'Flat plates on the wingtips that reach down to the water and slow the air escaping sideways.' },
  front: { name: 'Front engines', t: 'Eight turbojets, four on each side, used to get off the water and then shut down.' },
  nozzles: { name: 'Nozzles', t: 'They tilt down for take-off to push exhaust under the wing, then point straight back in flight.' },
  cruise: { name: 'Cruise engines', t: 'The two engines that stayed on. They sat on the tail until some time before 1979, then on a mast above the cockpit.' },
  fin: { name: 'Fin', t: 'Holds the stabiliser up in clean air, about 22 m above the keel.' },
  rudder: { name: 'Rudder', t: 'Runs down into the water, so it could steer the craft at low speed.' },
  stab: { name: 'Stabiliser', t: '37 m across with each half angled up by about 20 degrees. It holds the nose steady.' },
  elevators: { name: 'Elevators', t: 'Hinged along the back of the stabiliser. Too much of this control on take-off led to the loss in 1980.' },
};

// The film gets its own block at the very end of the page.
export const FILM = {
  h: 'Major reference: Mustard',
  name: 'What Happened To Giant Ekranoplans?', by: 'Mustard on YouTube', url: 'https://www.youtube.com/watch?v=yVdH_dYlVB8',
  t: 'This film was a major reference for the site. Much of the 3D model was worked out from screenshots of it, including the colours, the paint layout and the engine intakes, and then checked against old photographs of the KM. It is also one of the main sources for the story.',
};

export const SOURCES = [
  ['Wikipedia, Caspian Sea Monster', 'https://en.wikipedia.org/wiki/Caspian_Sea_Monster'],
  ['Wikipedia, Lun-class ekranoplan', 'https://en.wikipedia.org/wiki/Lun-class_ekranoplan'],
  ['Wikipedia, A-90 Orlyonok', 'https://en.wikipedia.org/wiki/A-90_Orlyonok'],
  ['Wikipedia, Rostislav Alexeyev', 'https://en.wikipedia.org/wiki/Rostislav_Alexeyev'],
  ['Wikipedia, Ground-effect vehicle', 'https://en.wikipedia.org/wiki/Ground-effect_vehicle'],
  ['Wikipedia, Hydrofoil', 'https://en.wikipedia.org/wiki/Hydrofoil'],
  ['Mustard, What Happened To Giant Ekranoplans?', 'https://www.youtube.com/watch?v=yVdH_dYlVB8'],
  ['Old Machine Press, Alexeyev KM Ekranoplan', 'https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/'],
  ['NASA, A survey of salt deposits in compressors of flight gas turbine engines, 1969', 'https://ntrs.nasa.gov/citations/19690007944'],
  ['Wikipedia, Alexander Lippisch', 'https://en.wikipedia.org/wiki/Alexander_Lippisch'],
  ['Wikipedia, Boeing 707', 'https://en.wikipedia.org/wiki/Boeing_707'],
  ['Russian Wikipedia, KM (ekranoplan)', 'https://ru.wikipedia.org/wiki/%D0%9A%D0%9C_(%D1%8D%D0%BA%D1%80%D0%B0%D0%BD%D0%BE%D0%BF%D0%BB%D0%B0%D0%BD)'],
  ['Airwar.ru, SM-1', 'http://www.airwar.ru/enc/sea/sm1.html'],
  ['FlightGear, Boeing 707 model by M. Kraus, GPL 3 or later', 'https://svn.code.sf.net/p/flightgear/fgaddon/trunk/Aircraft/707/'],
  ['Wikipedia, Manhattan', 'https://en.wikipedia.org/wiki/Manhattan'],
  ['Old Machine Press, SM-6 and A-90 Orlyonok', 'https://oldmachinepress.com/2019/11/20/alexeyev-sm-6-and-a-90-orlyonok-ekranoplans/'],
  ['MiGFlug, Lun-class ekranoplan', 'https://migflug.com/aircraft/lun-class-ekranoplan/'],
  ['MiGFlug, REGENT Viceroy first crewed flight', 'https://migflug.com/afterburner/regent-viceroy-seaglider-first-crewed-flight-ground-effect/'],
  ['Aviation Week, Viceroy first crewed flight', 'https://aviationweek.com/aerospace/advanced-air-mobility/regent-viceroy-completes-first-crewed-wing-ground-effect-flight'],
  ['CompositesWorld, Viceroy first crewed flight', 'https://www.compositesworld.com/news/regent-completes-first-crewed-flight-of-composites-intensive-viceroy-seaglider'],
  ['Defense News, DARPA ends Liberty Lifter', 'https://www.defensenews.com/air/2025/07/09/darpa-ends-cargo-seaplane-program-eyes-new-uses-for-tech/'],
  ['National Reconnaissance Office, KH-8 image of Kaspiysk', 'https://commons.wikimedia.org/wiki/File:Kaspiysk_rd_1968.jpg'],
] as const;
