const menu=document.querySelector('.naren-bar details');
if(menu){
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&menu.open){
      menu.open=false;
      menu.querySelector('summary').focus();
    }
  });
  document.addEventListener('click',e=>{
    if(!menu.contains(e.target)||e.target.closest('a'))menu.open=false;
  });
  menu.addEventListener('focusout',e=>{
    if(e.relatedTarget&&!menu.contains(e.relatedTarget))menu.open=false;
  });
}
