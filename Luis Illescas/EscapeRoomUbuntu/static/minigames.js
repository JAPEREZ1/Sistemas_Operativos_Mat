'use strict';
// Renderiza movimientos; la validación final siempre ocurre en Flask.
function mgNode(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function mgButton(text,fn,cls='button'){const e=mgNode('button',cls,text);e.type='button';e.addEventListener('click',fn);return e;}
function mgSvg(tag,attrs){const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);return e;}
function renderMiniGame(room,host,update){
  host.className='mini-game mini-'+room.kind;update('');
  const stage=mgNode('div','mini-stage'),note=mgNode('p','mini-note');note.setAttribute('role','status');host.append(stage,note);
  const soundClick=()=>{if(typeof beep==='function')beep();};
  if(room.kind==='cpu'){
    let queue=[];
    const render=()=>{
      stage.replaceChildren();const rail=mgNode('div','cpu-rail');rail.append(mgNode('span','engine','🚂 CPU'));
      queue.forEach(id=>{const job=room.jobs.find(j=>j.id===id),b=mgButton(id+' · '+job.seconds+' s',()=>{queue=queue.filter(x=>x!==id);soundClick();render();},'button wagon');b.setAttribute('aria-label','Sacar '+id);rail.append(b);});
      if(!queue.length)rail.append(mgNode('span','empty-rail','Añade los vagones aquí'));
      const pool=mgNode('div','job-pool');room.jobs.filter(j=>!queue.includes(j.id)).forEach(job=>{const b=mgButton('📦 '+job.id+' · '+job.seconds+' s',()=>{queue.push(job.id);soundClick();render();},'button job-card');b.setAttribute('aria-label','Añadir '+job.id+' '+job.seconds+' segundos');pool.append(b);});
      const timeline=mgNode('div','cpu-timeline');let elapsed=0;queue.forEach(id=>{const j=room.jobs.find(j=>j.id===id),s=mgNode('span','time-segment',id+' · '+elapsed+'–'+(elapsed+j.seconds));s.style.flexGrow=j.seconds;timeline.append(s);elapsed+=j.seconds;});
      stage.append(rail,pool,timeline);note.textContent=queue.length+'/4 vagones · toca un vagón para retirarlo';update(queue.join(','));
    };render();
  }else if(room.kind==='wires'){
    let selected=null;const links={};
    const render=()=>{
      stage.replaceChildren();const board=mgNode('div','wire-board'),svg=mgSvg('svg',{viewBox:'0 0 100 100',preserveAspectRatio:'none','aria-hidden':'true'});
      room.sources.forEach((s,i)=>{if(links[s.id]){const j=room.targets.findIndex(t=>t.id===links[s.id]);svg.append(mgSvg('path',{d:'M 32 '+(12.5+i*25)+' C 50 '+(12.5+i*25)+', 50 '+(12.5+j*25)+', 68 '+(12.5+j*25),fill:'none',stroke:['#2a9771','#c58b30','#467fc3','#a663a9'][i],'stroke-width':2}));}});board.append(svg);
      const left=mgNode('div','wire-column'),right=mgNode('div','wire-column');
      room.sources.forEach(s=>{const b=mgButton(s.label,()=>{selected=s.id;soundClick();render();},'button wire-node'+(selected===s.id?' selected':'')+(links[s.id]?' plugged':''));b.setAttribute('aria-label','Origen '+s.label);left.append(b);});
      room.targets.forEach(t=>{const b=mgButton(t.label,()=>{if(!selected){note.textContent='Toca primero un origen de la izquierda.';return;}for(const k of Object.keys(links))if(links[k]===t.id)delete links[k];links[selected]=t.id;selected=null;soundClick();render();},'button wire-node');b.setAttribute('aria-label','Destino '+t.label);right.append(b);});
      board.append(left,right);stage.append(board,mgButton('↺ Quitar cables',()=>{for(const k of Object.keys(links))delete links[k];selected=null;render();}));
      note.textContent=Object.keys(links).length+'/4 cables conectados';update(room.sources.map(s=>s.id+'>'+(links[s.id]||'?')).join(','));
    };render();
  }else if(room.kind==='firewall'){
    const zones={};let selected=null;
    const render=()=>{
      stage.replaceChildren();stage.append(mgNode('div','packet-flight','✉  ·  ✉  ·  ✉  →  🛡'));const cards=mgNode('div','packet-pool');
      room.packets.forEach(p=>{const b=mgButton(p.name+' · '+p.port,()=>{selected=p.port;soundClick();render();},'button packet'+(selected===p.port?' selected':''));b.draggable=true;b.setAttribute('aria-label','Paquete '+p.port);b.addEventListener('dragstart',e=>{selected=p.port;e.dataTransfer.setData('text/plain',String(p.port));});cards.append(b);});
      const docks=mgNode('div','packet-docks');for(const[id,title]of[['public','🌍 Público'],['private','🏠 Interno']]){
        const dock=mgNode('div','packet-dock '+id),target=mgButton(title,()=>{if(selected===null){note.textContent='Elige un paquete y toca su zona.';return;}zones[selected]=id;selected=null;soundClick();render();},'button dock-title');dock.append(target);
        const cargo=mgNode('div','dock-cargo');room.packets.filter(p=>zones[p.port]===id).forEach(p=>cargo.append(mgNode('span','port-pill',p.port)));dock.append(cargo);
        dock.addEventListener('dragover',e=>e.preventDefault());dock.addEventListener('drop',e=>{e.preventDefault();const p=Number(e.dataTransfer.getData('text/plain'));if(room.packets.some(x=>x.port===p)){zones[p]=id;selected=null;soundClick();render();}});docks.append(dock);
      }
      stage.append(cards,docks);note.textContent=Object.keys(zones).length+'/4 paquetes · arrastra o toca paquete + zona';update(['public','private'].map(id=>id+'='+room.packets.filter(p=>zones[p.port]===id).map(p=>p.port).sort((a,b)=>a-b).join(',')).join('|'));
    };render();
  }else if(room.kind==='pipes'){
    const pipes=[...room.pipes];
    const render=()=>{
      stage.replaceChildren();const track=mgNode('div','backup-track');track.append(mgNode('div','backup-source','🗄 SQLite →'));const grid=mgNode('div','pipe-grid');
      pipes.forEach((mask,i)=>{if(!mask){grid.append(mgNode('div','pipe-stone','🌲'));return;}const tile=mgButton('',()=>{pipes[i]=((pipes[i]<<1)&15)|((pipes[i]>>3)&1);soundClick();render();},'pipe-tile');tile.setAttribute('aria-label','Girar tramo '+(i+1));const svg=mgSvg('svg',{viewBox:'0 0 100 100','aria-hidden':'true'});
        [[1,50,0],[2,100,50],[4,50,100],[8,0,50]].forEach(([bit,x,y])=>{if(mask&bit){svg.append(mgSvg('line',{x1:50,y1:50,x2:x,y2:y,stroke:'#2e718a','stroke-width':27}));svg.append(mgSvg('line',{x1:50,y1:50,x2:x,y2:y,stroke:'#92e1f0','stroke-width':15}));}});svg.append(mgSvg('circle',{cx:50,cy:50,r:8,fill:'#d9fbff'}));tile.append(svg);grid.append(tile);
      });track.append(grid,mgNode('div','backup-destination','→ 💾 Otro disco'));stage.append(track);note.textContent='Entrada: fila superior · salida: fila inferior';update(pipes.join(','));
    };render();
  }else if(room.kind==='deadlock'){
    let owners={d:'A',n:'B'},finished=new Set(),actions=[],selected=null;const names={d:'💽 Disco',n:'🌐 Red'};
    const render=()=>{
      stage.replaceChildren();const pool=mgNode('div','resource-pool');pool.append(mgNode('strong','','Recursos libres'));
      for(const r of['d','n']){const b=mgButton(names[r]+(owners[r]?' → '+owners[r]:''),()=>{selected=r;soundClick();render();},'button resource'+(selected===r?' selected':''));b.disabled=owners[r]!==null;b.setAttribute('aria-label','Tomar '+(r==='d'?'Disco':'Red'));pool.append(b);}stage.append(pool);
      const arena=mgNode('div','process-arena');for(const p of['A','B']){
        const box=mgNode('div','process-station'+(finished.has(p)?' complete':''));box.append(mgNode('h4','','⚙ Proceso '+p+(finished.has(p)?' ✓':'')));
        const slots=mgNode('div','resource-slots');for(const r of['d','n'])slots.append(mgNode('span',owners[r]===p?'filled':'',owners[r]===p?names[r]:'· '+(r==='d'?'Disco':'Red')));box.append(slots);
        const give=mgButton('Dar recurso a '+p,()=>{if(selected===null){note.textContent='Selecciona un recurso libre arriba.';return;}owners[selected]=p;actions.push(selected+p);selected=null;soundClick();render();});give.disabled=finished.has(p);box.append(give);
        const run=mgButton('▶ Ejecutar '+p,()=>{actions.push('x'+p);finished.add(p);owners={d:null,n:null};selected=null;soundClick();render();},'button primary');run.disabled=finished.has(p)||!Object.values(owners).every(owner=>owner===p);box.append(run);
        const release=mgButton('⏸ Pausar '+p+' y liberar',()=>{actions.push('r'+p);for(const r of['d','n'])if(owners[r]===p)owners[r]=null;selected=null;soundClick();render();});release.disabled=finished.has(p);box.append(release);arena.append(box);
      }
      stage.append(arena,mgButton('↺ Reiniciar tablero',()=>{owners={d:'A',n:'B'};finished=new Set();actions=[];selected=null;render();}));note.textContent=finished.size+'/2 procesos terminados · '+actions.length+' movimientos';update(actions.join(','));
    };render();
  }
}
