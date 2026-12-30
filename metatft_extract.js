/* Executed as a read-only DOM evaluation after the user-authorized public comp
 * detail page is open and the intended level-board tab has been selected.
 * It deliberately does not automate authentication or use private endpoints.
 */
(compId, level) => {
  const name = document.getElementById(compId);
  const x = name?.closest('.CompRow');
  if (!x || !/^row_\d+$/.test(x.id)) throw Error('Exact composition not present');
  const rowId=x.id.slice(4), y=document.getElementById('Collapse_'+rowId);
  if (!y) throw Error('Open composition details and select exact level '+level);
  const board=[...y.querySelectorAll('#teambuilder_'+rowId+' polygon.teambuilder_hex_unit')].map(p=>{
    const i=p.parentElement.querySelector('image');
    if(!i)throw Error('Unknown board DOM');
    return {hex:p.id,name:i.getAttribute('alt'),src:i.getAttribute('href')};
  });
  if(board.length!==level)throw Error('Wrong level board or incomplete contents');
  const units=[...x.querySelectorAll('a[href^="/units/"]')].map(a=>{
    const u=a.querySelector('img[alt]:not([alt="Three Star Unit"]):not([alt="Unlockable Unit"])');
    if(!u)throw Error('Unknown unit DOM');
    return {name:u.alt,src:u.getAttribute('src'),cost:u.parentElement.className,
      stars:a.querySelector('img[alt="Three Star Unit"]')?3:null,
      unlocked:!!a.querySelector('img[alt="Unlockable Unit"]')};
  });
  return {row:{id:x.id,name:compId,text:x.innerText,units,
    images:[...x.querySelectorAll('img[alt]')].map(i=>({alt:i.alt,src:i.getAttribute('src')}))},
    board,details:y.innerText,level,observed_url:location.href};
}
