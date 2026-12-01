import {findAddress,nextCollection,todayInCalgary,shortDate,frequency} from './model.mjs';
const byId = id => document.getElementById(id);
const settings = JSON.parse(byId('page-data').textContent);
const address = byId('address'), date = byId('date'), results = byId('cart-results');
let bookPromise, sequence = 0, current = null;

async function loadBook() {
  if (typeof DecompressionStream === 'undefined') {
    const response = await fetch('./data/city.json');
    if (!response.ok) throw new Error('Index unavailable');
    return response.json();
  }
  const response = await fetch('./data/'+settings.index);
  if (!response.ok) throw new Error('Index unavailable');
  const blob = await response.blob();
  const magic = new Uint8Array(await blob.slice(0,2).arrayBuffer());
  // Some HTTP intermediaries may already have decompressed a .gz response.
  if (magic[0] === 31 && magic[1] === 139) {
    return new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).json();
  }
  return JSON.parse(await blob.text());
}

function node(tag,value,className='') {
  const element = document.createElement(tag);
  element.textContent = value;
  if (className) element.className = className;
  return element;
}

function render(match, example=false) {
  current = match;
  results.replaceChildren();
  byId('results-heading').textContent = (example ? 'Example · ' : '') + match.address;
  byId('feedback').textContent = '';
  for (const [colour, definition] of Object.entries(settings.carts)) {
    const rules = match.rules.filter(r=>r[0]===colour);
    const card = node('article','', 'cart '+colour.toLowerCase());
    card.append(node('p',colour+' cart','cart-label'),node('h3',definition.name));
    if (rules.length===0) {
      card.append(node('p','No schedule listed for this cart at this address. Check with the city.'));
    } else if (rules.length>1) {
      card.append(node('p','The city lists multiple schedules for this cart. Confirm your collection through the city calendar.'));
    } else {
      const rule = rules[0];
      const next = nextCollection(rule,date.value,settings.anchor,settings.holidays);
      const moved = next && next.date !== next.regular;
      card.append(node('p',next ? shortDate(next.date,{weekday:'short',month:'short',day:'numeric'}) : 'Date unavailable','next'),
                  node('p',moved ? 'City holiday change for single-family homes · usually '+shortDate(next.regular) : next ? 'Next regular cycle date' : 'Check the city calendar for this date','caption'));
      for (const [label,i,from,to] of [['Summer',1,5,6],['Winter',3,7,8]]) {
        const row = node('div','','season');
        row.append(node('strong',label+' · '+(rule[i] || 'Weekday not supplied')),node('span',frequency(rule[i+1])),node('small',shortDate(rule[from])+' – '+shortDate(rule[to])));
        card.append(row);
      }
    }
    results.append(card);
  }
  byId('result-panel').hidden=false;
}

function reset() {
  ++sequence;
  current = null;
  results.replaceChildren();
  byId('result-panel').hidden=true;
  byId('choices').replaceChildren();
  byId('feedback').textContent='';
}
date.value=todayInCalgary();
address.addEventListener('input',reset);
date.addEventListener('change',()=>{ if(current && date.value) render(current); else reset(); });
byId('sample').addEventListener('click',()=>{
  reset();
  address.value=settings.example;
  if (!date.value) date.value=todayInCalgary();
  render({address:settings.example,rules:settings.sampleRules},true);
});
byId('lookup').addEventListener('submit', async event=>{
  event.preventDefault(); reset();
  const version=sequence;
  const query=address.value.trim();
  if (!query || !date.value) return;
  if (query.toUpperCase()===settings.example) {render({address:settings.example,rules:settings.sampleRules});return;}
  byId('feedback').textContent='Opening the citywide address file…';
  try {
    bookPromise ||= loadBook().catch(error=>{bookPromise=undefined;throw error;});
    const book=await bookPromise;
    if(version!==sequence) return;
    const found=findAddress(book,query);
    if (found.length===1) { render(found[0]); return; }
    if (found.length===0) {
      byId('feedback').textContent='No exact service address found. Check the street type, quadrant and unit number. The city calendar can help with unlisted addresses.';
      return;
    }
    byId('feedback').textContent='This address matches more than one street. Choose the correct quadrant.';
    for (const row of found) {
      const choice=node('button',row.address);
      choice.type='button';
      choice.addEventListener('click',()=>{ address.value=row.address;byId('choices').replaceChildren();render(row); });
      byId('choices').append(choice);
    }
  } catch {
    if (version===sequence) byId('feedback').textContent='The address file could not be opened. Try again or use the City of Calgary calendar below.';
  }
});
