const suffixes = {
  AVENUE:'AV', AVE:'AV', BOULEVARD:'BV', BLVD:'BV', ROAD:'RD', STREET:'ST', DRIVE:'DR',
  COURT:'CO', CRESCENT:'CR', CRES:'CR', TRAIL:'TR', TERRACE:'TC', LANE:'LN', PLACE:'PL',
  WAY:'WY', CIRCLE:'CI', CLOSE:'CL', PARKWAY:'PY', PARK:'PA', GROVE:'GV', GARDENS:'GD',
  HEIGHTS:'HT', HILL:'HL', RISE:'RI', GATE:'GA', LANDING:'LD', BAY:'BA', MANOR:'MR',
  POINT:'PT', SQUARE:'SQ', MEWS:'ME', GARDEN:'GD', COMMON:'CM', GREEN:'GR', VIEW:'VW'
};
const directions = {NORTHWEST:'NW',NORTHEAST:'NE',SOUTHWEST:'SW',SOUTHEAST:'SE'};
const dayNames = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const dayMs = 86400000;

export function parts(raw) {
  let value = raw.trim().toUpperCase().replace(/[.,]/g,'').replace(/\s+/g,' ')
    .replace(/\s+CALGARY(?: AB| ALBERTA)?$/,'').replace(/ (NORTH|SOUTH) (EAST|WEST)$/, (_,a,b)=>' '+a[0]+b[0]).replace(/^(?:UNIT|APT|SUITE)\s+(\w+)\s+/,'#$1 ')
    .replace(/^#?(\w+)-(\d+\w*)\s+/,'#$1 $2 ').replace(/^#\s+/, '#');
  const tokens = value.split(' ');
  const house = tokens.splice(0,value.startsWith('#') ? 2 : 1).join(' ');
  if (tokens.length) tokens[tokens.length-1] = directions[tokens.at(-1)] || tokens.at(-1);
  const quadrant = /^(?:NW|SW|NE|SE)$/.test(tokens.at(-1));
  const index = tokens.length - (quadrant ? 2 : 1);
  if (index===1 && /^(?:STREET|ST|AVENUE|AVE|AV)$/.test(tokens[index])) tokens[0]=tokens[0].replace(/^(\d+)(?:ST|ND|RD|TH)$/,'$1');
  const original = tokens.join(' ');
  if (index >= 0) tokens[index] = suffixes[tokens[index]] || tokens[index];
  return {number:house, original, street:tokens.join(' '), quadrant};
}

export function findAddress(book, query) {
  const {number,original,street,quadrant} = parts(query);
  if (!street || !number) return [];
  const full = new Set([original,street]);
  const candidates = quadrant ? [...full].filter(key => Object.hasOwn(book.streets,key))
    : Object.keys(book.streets).filter(key => full.has(key) || full.has(key.replace(/ (SW|SE|NW|NE)$/,'')));
  const matches = [];
  for (const key of candidates) {
    for (const [profile, numbers] of book.streets[key]) {
      if (numbers.split('|').includes(number)) {
        matches.push({address:number+' '+key, rules:book.profiles[profile].map(id => book.rules[id])});
      }
    }
  }
  return matches;
}

export function todayInCalgary(now=new Date()) {
  const fields = new Intl.DateTimeFormat('en-CA',{timeZone:'America/Edmonton', year:'numeric', month:'2-digit',day:'2-digit'}).formatToParts(now);
  const value = type => fields.find(p => p.type===type).value;
  return [value('year'),value('month'),value('day')].join('-');
}

function dayNumber(iso) { return Date.parse(iso+'T00:00:00Z') / dayMs; }
function asIso(day) { return new Date(day*dayMs).toISOString().slice(0,10); }

export function cycle(rule, target, anchor) {
  const [,summerDay,summerFreq,winterDay,winterFreq,ss,se,ws,we] = rule;
  const known = [[ss,se,summerDay,summerFreq],[ws,we,winterDay,winterFreq]].sort((a,b)=>a[0].localeCompare(b[0]));
  const current = known.findIndex(([start,end])=> target>=start && target<=end);
  if (current < 0 || !known[current][2] || !known[current][3]) return null;
  const windows = [known[current]];
  const following = known[current+1];
  if (following && dayNumber(following[0]) === dayNumber(known[current][1])+1) windows.push(following);
  let first = null;
  for (const [start,end,weekday,interval] of windows) {
    if (!weekday || !interval) continue;
    const from = Math.max(dayNumber(target),dayNumber(start));
    // The city defines even using the Monday of July 17, 2017, including across New Year.
    for (let day=from; day<=Math.min(from+13,dayNumber(end)); day++) {
      if (dayNames[new Date(day*dayMs).getUTCDay()]!==weekday) continue;
      const even = Math.floor((day-dayNumber(anchor))/7)%2 === 0;
      if (interval==='EVERY' || (interval==='EVEN' && even) || (interval==='ODD' && !even)) {
        const iso=asIso(day);
        if (!first || iso<first) first=iso;
        break;
      }
    }
  }
  return first;
}

export function nextCollection(rule, target, anchor, changes) {
  const next = cycle(rule,target,anchor);
  if (!next) return null;
  const dates = [next, ...Object.keys(changes).filter(iso=>iso<target && changes[iso]>=target && cycle(rule,iso,anchor)===iso)];
  return dates.map(regular=>({regular, date:changes[regular] || regular}))
    .sort((a,b)=>a.date.localeCompare(b.date))[0];
}

export function frequency(value) {
  return ({EVERY:'Weekly',EVEN:'Every two weeks · even cycle',ODD:'Every two weeks · odd cycle'})[value] || value || 'Frequency not supplied';
}

export function shortDate(iso,options={month:'short', day:'numeric',year:'numeric'}) {
  return new Intl.DateTimeFormat('en-CA',{timeZone:'UTC',...options}).format(new Date(iso+'T00:00:00Z'));
}
