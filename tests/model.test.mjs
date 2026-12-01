import test from 'node:test';
import assert from 'node:assert/strict';
import {parts,findAddress,cycle,nextCollection,todayInCalgary} from '../web/model.mjs';
const r=['Blue','Friday','EVERY','Friday','EVERY','2026-04-19','2026-10-31','2026-11-01','2027-04-17'];
const changes={'2026-12-25':'2026-12-28','2027-01-01':'2027-01-04'};
const anchor='2017-07-17';

test('address variants, full quadrant and exact house matching',()=>{
  const book={profiles:[[0]],rules:[r],streets:{'17 AV NE':[[0,'#102 215|19']],'17 AV NW':[[0,'19']]}};
  for(const q of ['Unit 102, 215 17th Avenue North East','102-215 17 AV N.E.','#102 215 17 Avenue NE'])
    assert.equal(findAddress(book,q)[0].address,'#102 215 17 AV NE');
  assert.equal(findAddress(book,'19 17th Ave').length,2);
  assert.equal(findAddress(book,'1 17th Ave').length,0);
  assert.equal(parts('333 Edith Road North West').street,'EDITH RD NW');
  assert.equal(parts('24 First Avenue NE').street,'FIRST AV NE');
});
test('bounded seasonal intervals, Calgary clock and documented even-week reference',()=>{
  assert.equal(cycle(r,'2026-12-24',anchor),'2026-12-25');
  assert.equal(cycle(r,'2027-04-18',anchor),null);
  const testRule=['Black','Monday','EVEN','Monday','EVEN','2017-06-01','2017-10-31','2017-11-01','2018-04-20'];
  assert.equal(cycle(testRule,'2017-07-17',anchor),'2017-07-17');
  assert.equal(cycle(testRule,'2017-07-18',anchor),'2017-07-31');
  const odd=[...testRule];odd[2]='ODD';
  assert.equal(cycle(odd,'2017-07-17',anchor),'2017-07-24');
  const missing=[...r];missing[1]='';
  assert.equal(cycle(missing,'2026-05-15',anchor),null);
  assert.equal(todayInCalgary(new Date('2027-01-01T02:35:00Z')),'2026-12-31');
});
test('Friday moves to Monday; visitors looking on intervening weekend see the moved date',()=>{
  for(const target of ['2026-12-24','2026-12-25','2026-12-26','2026-12-28'])
    assert.deepEqual(nextCollection(r,target,anchor,changes),{regular:'2026-12-25',date:'2026-12-28'});
  assert.deepEqual(nextCollection(r,'2026-12-29',anchor,changes),{regular:'2027-01-01',date:'2027-01-04'});
  assert.deepEqual(nextCollection(r,'2027-01-05',anchor,changes),{regular:'2027-01-08',date:'2027-01-08'});
});
