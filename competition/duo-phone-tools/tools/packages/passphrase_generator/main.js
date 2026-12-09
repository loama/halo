// Uniform integers in [0, n) from Duo's secure random bytes, by rejection (no modulo bias).
var __pool = [];
function byte() { if (!__pool.length) __pool = duo.call("random.bytes", { count: 256 }); return __pool.pop(); }
function uniform(n) {
  if (n <= 1) return 0;
  if (n <= 256) { var lim = 256 - (256 % n), b; do { b = byte(); } while (b >= lim); return b % n; }
  var lim32 = 4294967296 - (4294967296 % n), v;
  do { v = ((byte() * 16777216) + (byte() << 16) + (byte() << 8) + byte()) >>> 0; } while (v >= lim32);
  return v % n;
}

var WORDS = "able acid aged also area army away baby back ball band bank base bath bear beat bell belt best bike bird blue boat body bold bone book boot born boss both bowl bulk burn bush busy cake calm camp card care cart case cash cast cave cell chef chin chip city clay clip club coal coat code coin cold cook cool copy corn cost crew crop cube cure dark data date dawn deal dear deck deep deer desk dial dice diet dish dock door dose dove down draw drum duck dune dust duty each earn ease east easy echo edge epic even exit face fact fair fall farm fast fern file film fine fire firm fish five flag flat flow foam fold folk food foot fork form fort four free frog fuel full fund gain game gate gear gift girl glad glow goal goat gold golf good gown grab gray grid grin grip grow gulf hair half hall hand hard harp hawk head heat herb hero high hill hint hold hole home hood hook hope horn host hour huge hunt idea inch iron isle item jade jazz join joke jump jury keen keep kelp kind king kite knee knot lake lamb lamp land lane last lava lawn lead leaf lean left lens life lift lily lime line link lion list load loaf lock loft logo long loop lord loud love luck lung made mail main make mall many maple mark mask mast meal mean meat melt menu mild mile milk mill mind mine mint mist mode mole moon moss most moth move much mule nail name navy near neat neck nest news next nice nine node noon norm nose note oak oath oboe open oval oven owl pace pack page pail palm park part pass past path peak pear peel pine pink pipe plan play plot plum poem poet pole pond pony pool port pose post pour pull pump pure quiz race rack raft rail rain ramp rank rare reed reef rest rice rich ride ring ripe rise road rock role roof room root rope rose ruby rule rush safe sage sail salt sand save seal seat seed self send ship shoe shop shot show side sign silk sing site size skin sled slow snow soap sock soda sofa soft soil song soup spin spot star stay stem step stew stop suit surf swan swim tail tale talk tall tank tape task team tent term test text tide tile time tiny tire toad tool town tray tree trim trip tube tuna tune twin type unit vase vast verb vest view vine visa void vote wade wage wall wand warm wave weed week well west whip wide wild will wind wine wing wire wise wolf wood wool word work yard yarn year yoga zero zone acorn adult agent alarm album alert alley amber angle ankle apple apron arena arrow aspen atlas attic award bacon badge baker basin beach bench berry bison blade blank blaze bloom board bonus booth brain brass bread brick bride brook brush cabin cable camel canal candy canoe cargo carol".split(" ");

function run(input) {
  var n = Math.floor(Number(input.words));
  if (!(n >= 3 && n <= 20)) throw new Error("words must be 3 to 20");
  var sep = input.separator === undefined ? "-" : String(input.separator).slice(0, 3), list = [];
  for (var i = 0; i < n; i++) {
    var w = WORDS[uniform(WORDS.length)];
    list.push(input.capitalize ? w[0].toUpperCase() + w.slice(1) : w);
  }
  var bits = n * 9;
  if (input.add_number) { list.push(String(uniform(100))); bits += 6; }
  var phrase = list.join(sep);
  return { text: { en: phrase + "\n" + n + " words, about " + bits + " bits of entropy.", es: phrase + "\n" + n + " palabras, unos " + bits + " bits de entropía." },
           data: { passphrase: phrase, words: n, separator: sep, entropy: bits } };
}
