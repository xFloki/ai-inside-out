<script module lang="ts">
  export const meta = {
    name: 'Scatter',
    group: 'Data views',
    summary:
      'Points in 2D on a canvas, for embedding maps and datasets, smooth up to tens of thousands of points. Hover finds the nearest point, a click selects it, and the map zooms and pans.',
    usage: `<Scatter
  label="Word embeddings projected to two dimensions"
  points={words}                       // { x, y, label?, group?, kind?, r? }[]
  groups={[{ id: 'animals', label: 'animals', kind: 'vector' }, …]}
  axes={false}                         // embedding maps: a faint grid, no axes
  bind:selected                        // index or null; a click sets it
  highlight={[selected, ...neighbours]}
  links={neighbours.map((j) => [selected, j])}
  labels="highlight"                   // 'none' | 'hover' | 'highlight' | 'all'
  bind:this={map}                      // map.resetView()
/>

Other props: kind ('vector'), height (420), xLabel, yLabel, xDomain, yDomain,
aspect ('fill' | 'equal'), zoomable (true), onhover, onselect.
Put it in a <Piece grid={false}>: the map draws its own grid.`,
  };
</script>

<script lang="ts">
  import { Piece, Readout, Toggle, type ColorKind } from '@kit';
  import { createRng, randn } from '@core/rng';
  import Scatter, { type ScatterPoint } from '../Scatter.svelte';

  // A made-up embedding map: five topics, each a band of related words. Words that are
  // neighbours in a list land near each other, the way similar words do in a real map.
  const TOPICS: {
    id: string;
    kind: ColorKind;
    at: [number, number];
    size: [number, number];
    tilt: number;
    words: string;
  }[] = [
    {
      id: 'animals',
      kind: 'vector',
      at: [-7.6, 2.5],
      size: [2.1, 1.0],
      tilt: 0.35,
      words:
        'cat kitten lynx leopard tiger lion cheetah jaguar panther wolf fox dog puppy coyote hyena bear panda koala otter beaver badger weasel ferret skunk raccoon squirrel chipmunk mouse rat hamster gerbil rabbit hare hedgehog mole bat deer elk moose reindeer antelope gazelle bison buffalo yak ox cow bull calf sheep lamb goat pig boar horse pony donkey mule zebra giraffe camel llama alpaca elephant rhino hippo monkey gorilla chimpanzee baboon lemur sloth armadillo anteater kangaroo wallaby wombat platypus seal walrus dolphin whale orca shark salmon trout eagle hawk falcon owl crow raven sparrow robin finch pigeon dove swan goose duck heron stork pelican penguin parrot flamingo peacock turkey rooster frog toad newt lizard gecko iguana snake cobra python turtle tortoise crocodile alligator',
    },
    {
      id: 'foods',
      kind: 'token',
      at: [0.2, 3.4],
      size: [2.3, 0.9],
      tilt: -0.2,
      words:
        'bread toast bagel croissant muffin pancake waffle biscuit cracker pretzel rice pasta noodles spaghetti lasagna ravioli risotto couscous porridge cereal granola soup stew broth curry chili salad sandwich burger pizza taco burrito sushi dumpling omelette egg bacon sausage ham steak meatball kebab cheese butter yogurt cream milk custard pudding cake pie tart brownie cookie donut chocolate caramel toffee fudge candy honey jam syrup sugar salt pepper garlic onion leek carrot potato tomato cucumber lettuce spinach kale cabbage broccoli cauliflower pea bean lentil chickpea corn mushroom pumpkin squash zucchini eggplant radish beet turnip celery apple pear peach plum cherry grape lemon lime orange mango banana pineapple melon kiwi fig coconut strawberry raspberry blueberry almond walnut peanut cashew pistachio olive vinegar mustard ketchup',
    },
    {
      id: 'cities',
      kind: 'param',
      at: [7.8, 2.0],
      size: [2.0, 1.1],
      tilt: -0.5,
      words:
        'London Manchester Liverpool Edinburgh Glasgow Dublin Paris Lyon Marseille Brussels Amsterdam Berlin Hamburg Munich Frankfurt Cologne Zurich Geneva Vienna Prague Warsaw Budapest Bucharest Sofia Belgrade Zagreb Athens Rome Milan Naples Venice Florence Madrid Barcelona Valencia Seville Lisbon Porto Oslo Stockholm Helsinki Copenhagen Kyiv Istanbul Ankara Cairo Tunis Algiers Casablanca Dakar Accra Lagos Nairobi Johannesburg Tehran Baghdad Riyadh Dubai Doha Jerusalem Beirut Amman Karachi Lahore Delhi Mumbai Kolkata Chennai Bangalore Dhaka Kathmandu Colombo Bangkok Hanoi Manila Jakarta Singapore Taipei Shenzhen Guangzhou Shanghai Beijing Seoul Busan Tokyo Osaka Kyoto Sydney Melbourne Brisbane Perth Auckland Wellington Vancouver Seattle Portland Denver Phoenix Austin Houston Dallas Chicago Detroit Toronto Ottawa Montreal Boston Atlanta Miami Havana Bogota Medellin Quito Lima Santiago Montevideo Brasilia Recife Caracas',
    },
    {
      id: 'jobs',
      kind: 'prob',
      at: [4.0, -3.3],
      size: [2.4, 0.9],
      tilt: 0.15,
      words:
        'doctor nurse surgeon dentist pharmacist therapist midwife paramedic vet lawyer judge clerk notary accountant auditor banker broker cashier economist engineer architect surveyor builder carpenter plumber electrician welder mason roofer painter plasterer mechanic machinist driver pilot sailor captain conductor courier porter farmer fisher shepherd gardener forester miner baker butcher chef cook waiter barista brewer grocer florist tailor weaver cobbler jeweller barber hairdresser writer poet editor journalist reporter translator librarian publisher actor dancer singer musician composer drummer pianist violinist sculptor potter photographer designer illustrator animator programmer analyst scientist chemist physicist biologist geologist astronomer mathematician statistician professor teacher tutor principal soldier officer detective guard firefighter ranger diplomat senator mayor minister priest monk athlete coach referee jockey janitor cleaner nanny butler secretary receptionist manager director founder investor',
    },
    {
      id: 'objects',
      kind: 'attention',
      at: [-4.2, -3.2],
      size: [2.2, 1.0],
      tilt: -0.25,
      words:
        'table chair sofa couch bench stool desk shelf cabinet drawer wardrobe bed pillow blanket mattress curtain carpet rug lamp candle lantern mirror clock vase window door key lock hinge handle hammer nail screw wrench pliers saw drill chisel ladder bucket broom mop sponge towel soap brush comb razor scissors needle thread button zipper pocket wallet purse bag backpack suitcase umbrella hat cap scarf glove sock shoe boot sandal belt cup mug glass bottle jar bowl plate fork spoon knife pan pot kettle toaster oven stove fridge freezer blender phone laptop tablet keyboard monitor scanner camera radio speaker headphones battery cable plug socket switch bulb pen pencil eraser ruler notebook envelope stamp paperclip stapler tape glue box crate basket barrel rope chain',
    },
  ];

  const rng = createRng(2027);
  const points: ScatterPoint[] = [];
  for (const topic of TOPICS) {
    const words = topic.words.split(' ');
    const phase = rng() * Math.PI * 2;
    const cos = Math.cos(topic.tilt);
    const sin = Math.sin(topic.tilt);
    words.forEach((word, i) => {
      const t = i / (words.length - 1);
      // A wavy band through the topic, plus noise; a few words stray further out.
      const stray = rng() < 0.06 ? 2.4 : 1;
      const u = (t - 0.5) * 2 * topic.size[0] + randn(rng) * 0.75 * stray;
      const v = Math.sin(t * 5 + phase) * topic.size[1] + randn(rng) * 0.7 * stray;
      points.push({
        x: topic.at[0] + u * cos - v * sin,
        y: topic.at[1] + u * sin + v * cos,
        label: word,
        group: topic.id,
      });
    });
  }
  const groups = TOPICS.map((t) => ({ id: t.id, label: t.id, kind: t.kind }));

  const K = 5;

  let selected = $state<number | null>(null);
  let allLabels = $state(true);
  let map: Scatter | undefined = $state();

  /** The K points closest to the selected one on the map. */
  const neighbours = $derived.by(() => {
    if (selected === null) return [];
    const from = points[selected];
    return points
      .map((p, i) => ({ i, d: Math.hypot(p.x - from.x, p.y - from.y) }))
      .filter((n) => n.i !== selected)
      .sort((a, b) => a.d - b.d)
      .slice(0, K)
      .map((n) => n.i);
  });
  const highlight = $derived(selected === null ? [] : [selected, ...neighbours]);
  const links = $derived(
    selected === null ? [] : neighbours.map((j): [number, number] => [selected as number, j]),
  );
  const topicOf = (i: number) => TOPICS.find((t) => t.id === points[i].group);

  function reset() {
    selected = null;
    allLabels = true;
    map?.resetView();
  }
</script>

<Piece
  id="kit-scatter"
  title="A map of {points.length} word embeddings"
  data="illustrative"
  prompt="Click a word to link it to its five nearest neighbours. Zoom into a topic with + or a pinch."
  source="web/src/kit/demos/21-scatter.demo.svelte"
  grid={false}
  onreset={reset}
>
  <Scatter
    bind:this={map}
    label="A made-up two-dimensional map of {points.length} word embeddings in five topics: animals, foods, cities, jobs and objects."
    {points}
    {groups}
    axes={false}
    bind:selected
    {highlight}
    {links}
    labels={allLabels ? 'all' : 'highlight'}
  />

  {#snippet readout()}
    {#if selected !== null}
      <Readout
        label="selected"
        value={points[selected].label ?? ''}
        kind={topicOf(selected)?.kind}
        hint={String(points[selected].group)}
      />
      <Readout
        label="nearest neighbours"
        value={neighbours.map((j) => points[j].label).join(' · ')}
      />
    {:else}
      <Readout label="selected" value="nothing" hint="click a point" />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Toggle label="Label every word that fits" bind:checked={allLabels} />
  {/snippet}
</Piece>
