
function filterQuotes(){
  var q=document.getElementById('kw').value.trim().toLowerCase();
  var theme=document.querySelector('.chip.on').dataset.theme;
  var n=0;
  document.querySelectorAll('.q').forEach(function(el){
    var t=el.dataset.theme, txt=el.innerText.toLowerCase();
    var ok=(theme==='all'||t===theme)&&(q===''||txt.indexOf(q)>-1);
    el.style.display=ok?'':'none'; if(ok)n++;
  });
  document.getElementById('count').textContent=n+' 条';
}
document.addEventListener('DOMContentLoaded',function(){
  document.querySelectorAll('.chip').forEach(function(c){
    c.addEventListener('click',function(){
      document.querySelectorAll('.chip').forEach(function(x){x.classList.remove('on')});
      c.classList.add('on'); filterQuotes();
    });
  });
  var kw=document.getElementById('kw');
  if(kw){kw.addEventListener('input',filterQuotes); filterQuotes();}
});
