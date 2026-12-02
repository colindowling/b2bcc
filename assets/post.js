// Nav behaviour (same as index.html) + lazy inline Calendly for article pages.
(function(){
  var n=document.querySelector('.nav'); if(n){var f=function(){n.classList.toggle('scrolled',window.scrollY>90)};addEventListener('scroll',f,{passive:true});f();}
  var b=document.getElementById('menuBtn'),m=document.getElementById('mnav');
  if(b&&m){b.addEventListener('click',function(){var o=m.classList.toggle('open');b.setAttribute('aria-expanded',String(o));});}
  document.querySelectorAll('[data-book],a[href="/#contact"]').forEach(function(a){a.addEventListener('click',function(e){var bk=document.getElementById('book');if(bk){e.preventDefault();if(m)m.classList.remove('open');bk.scrollIntoView({behavior:'smooth'});load();}});});
  var done=false;function load(){if(done)return;done=true;var l=document.createElement('link');l.rel='stylesheet';l.href='https://assets.calendly.com/assets/external/widget.css';document.head.appendChild(l);var s=document.createElement('script');s.src='https://assets.calendly.com/assets/external/widget.js';s.async=true;document.body.appendChild(s);}
  var cal=document.getElementById('cal');
  if(cal&&'IntersectionObserver' in window){new IntersectionObserver(function(es,o){if(es.some(function(e){return e.isIntersecting})){load();o.disconnect();}},{rootMargin:'600px'}).observe(cal);}else load();
  if(location.hash==='#book')load();
  var chips=[].slice.call(document.querySelectorAll('.chip'));
  if(chips.length){
    chips.forEach(function(b){b.addEventListener('click',function(){
      chips.forEach(function(x){x.classList.toggle('on',x===b);});
      var f=b.getAttribute('data-f');
      [].slice.call(document.querySelectorAll('.sc')).forEach(function(c){
        c.style.display=(f==='all'||c.getAttribute('data-t')===f||c.getAttribute('data-k')===f)?'':'none';
      });
    });});
  }
})();
