const {useState,useEffect}=React, h=htm.bind(React.createElement), inr=n=>'₹'+Number(n).toLocaleString('en-IN');
const api=async(u,o)=>{const r=await fetch(u,o),d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'Please check the details');return d};
const form=e=>{e.preventDefault();return new FormData(e.target)};
const run=p=>p.catch(x=>alert(x.message));
const useData=(u,init)=>{const [d,set]=useState(init);const load=()=>run(api(u).then(set));useEffect(()=>{load()},[u]);return [d,load]};
const img=p=>p.image?'/media/'+p.image:'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><rect width="9" height="9" fill="%23eee6ea"/><circle cx="4.5" cy="4.5" r="2" fill="none" stroke="%23a8834b" stroke-width=".4"/></svg>';

function Shop({cat,add}){
  const [f,set]=useState({s:'',sort:'',max:'',page:1});
  const [list]=useData('/api/products?'+new URLSearchParams(Object.fromEntries(Object.entries({...f,cat}).filter(x=>x[1]))),[]);
  const up=v=>set({...f,page:1,...v});
  return h`<div class=pills><input placeholder="Search jewellery" onChange=${e=>up({s:e.target.value})}/>
    <select onChange=${e=>up({sort:e.target.value})}><option value="">Newest</option><option value=low>Price: low to high</option><option value=high>Price: high to low</option></select>
    <select onChange=${e=>up({max:e.target.value})}><option value="">All prices</option><option value=25000>Up to ₹25,000</option><option value=50000>Up to ₹50,000</option></select></div>
  <div class=grid>${list.map(p=>h`<div class=card key=${p.id}><a href=${'#/product/'+p.id} onClick=${()=>sessionStorage.p=JSON.stringify(p)}><img src=${img(p)} alt=${p.name}/><div class=name>${p.name}</div><b>${inr(p.price)}</b></a><button disabled=${p.stock<1} onClick=${()=>add(p)}>${p.stock<1?'Sold out':'Add to cart'}</button></div>`)}</div>
  <button disabled=${f.page<2} onClick=${()=>set({...f,page:f.page-1})}>Previous</button><button disabled=${list.length<24} onClick=${()=>set({...f,page:f.page+1})}>Next</button>`}

function Product({add}){const p=JSON.parse(sessionStorage.p||'null');if(!p)return h`<a href="#/">Back to shop</a>`;
  return h`<div class=detail><div><img src=${img(p)} alt=${p.name}/>${p.video&&h`<video controls src=${'/media/'+p.video}/>`}</div><div><h1>${p.name}</h1><h2>${inr(p.price)}</h2><p>${p.description}</p><button onClick=${()=>add(p)}>Add to cart</button></div></div>`}

function Cart({cart,setCart}){
  const items=Object.values(cart),[done,set]=useState(null);
  if(done)return h`<h1>Order #${done.id} placed</h1><a href=${'#/invoice/'+done.token}>View invoice</a>`;
  if(!items.length)return h`<h1>Your cart is empty</h1><a href="#/">Browse jewellery</a>`;
  const submit=e=>{const d=Object.fromEntries(form(e));run(api('/api/orders',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({...d,cart:Object.fromEntries(items.map(i=>[i.id,i.qty]))})}).then(o=>{set(o);setCart({})}))};
  return h`<h1>Your cart</h1>${items.map(i=>h`<p key=${i.id}>${i.name} × ${i.qty} = ${inr(i.price*i.qty)} <button onClick=${()=>{const c={...cart};delete c[i.id];setCart(c)}}>Remove</button></p>`)}
  <h2>Total ${inr(items.reduce((a,i)=>a+i.price*i.qty,0))}</h2><p>Cash on delivery. Prices include 3% GST.</p>
  <form onSubmit=${submit}><input name=name placeholder=Name required/><input name=phone placeholder=Phone pattern="[0-9]{10}" required/><textarea name=address placeholder=Address required/><input name=state defaultValue=Gujarat required/><input name=coupon placeholder="Coupon code"/><button>Place order</button></form>`}

function Invoice({token}){const [o]=useData('/api/invoice/'+token,null);if(!o)return null;
  return h`<h1>${o.status==='cancelled'?'Cancelled order':'Tax invoice'} #${o.id}</h1><p>Happy Jewellers, Surat</p><p>${o.name}, ${o.address}, ${o.state}</p>${o.items.map((i,n)=>h`<p key=${n}>${i.name} × ${i.qty} @ ${inr(i.price)}</p>`)}<p>Discount ${inr(o.discount)}<br/>Taxable ₹${o.taxable}<br/>${o.state.trim().toLowerCase()==='gujarat'?'CGST + SGST':'IGST'} (3%) ₹${o.tax}</p><h2>Total ${inr(o.total)}</h2><button onClick=${()=>print()}>Print</button>`}

function Track(){const [o,set]=useState(null);
  return h`<h1>Track order</h1><form onSubmit=${e=>run(api('/api/track?'+new URLSearchParams(form(e))).then(set))}><input name=id type=number placeholder="Order number" required/><input name=phone placeholder=Phone required/><button>Track</button></form>${o&&h`<h2>${o.status}</h2><a href=${'#/invoice/'+o.token}>Invoice</a>`}`}

function Admin({cats,reload}){
  const [d,set]=useState(null),[edit,setEdit]=useState({});
  const load=()=>api('/api/admin/data').then(set);useEffect(()=>{load().catch(()=>{})},[]);
  const post=u=>e=>{const t=e.target;run(api(u,{method:'POST',body:form(e)}).then(()=>{t.reset();setEdit({});reload();return load()}))};
  if(!d)return h`<h1>Admin login</h1><form onSubmit=${post('/api/admin/login')}><input name=password type=password required/><button>Log in</button></form>`;
  return h`<h1>Admin</h1><h2>${edit.id?'Edit':'Add'} product</h2><form key=${edit.id||0} onSubmit=${post('/api/admin/product')}><input type=hidden name=id value=${edit.id||0}/><input name=name placeholder=Name defaultValue=${edit.name} required/>
    <select name=category_id defaultValue=${edit.category_id}>${cats.map(c=>h`<option key=${c.id} value=${c.id}>${c.name}</option>`)}</select><input name=price type=number min=1 placeholder=Price defaultValue=${edit.price} required/><input name=stock type=number min=0 placeholder=Stock defaultValue=${edit.stock} required/><textarea name=description placeholder=Description defaultValue=${edit.description}/><select name=active defaultValue=${String(edit.active??true)}><option value=true>Visible</option><option value=false>Hidden</option></select><input type=file name=image/><button>Save</button></form>
  <h2>Category and coupon</h2><form onSubmit=${post('/api/admin/category')}><input name=name placeholder="Category name" required/><button>Add category</button></form><form onSubmit=${post('/api/admin/coupon')}><input name=code placeholder=Coupon required/><input name=percent type=number min=1 max=90 placeholder="% off" required/><button>Save coupon</button></form>
  <h2>GST summary</h2>${d.gst.map(g=>h`<p key=${g.month}>${g.month}: ${g.orders} orders, taxable ₹${g.taxable}, tax ₹${g.tax}, total ${inr(g.total)}</p>`)}
  <h2>Orders</h2>${d.orders.map(o=>h`<form key=${o.id+o.status} onSubmit=${post('/api/admin/order')}>#${o.id} ${o.name} ${o.phone} ${inr(o.total)} <input type=hidden name=id value=${o.id}/><select name=status defaultValue=${o.status}>${['placed','paid','shipped','delivered','cancelled'].map(s=>h`<option key=${s}>${s}</option>`)}</select><button>Update</button></form>`)}
  <h2>Products</h2>${d.products.map(p=>h`<p key=${p.id}>${p.name} ${inr(p.price)} (${p.stock}) <button onClick=${()=>{setEdit(p);scrollTo(0,0)}}>Edit</button></p>`)}`}

function App(){
  const [route,setRoute]=useState(location.hash),[cats,reload]=useData('/api/categories',[]);
  const [cart,setCart]=useState(()=>JSON.parse(localStorage.cart||'{}'));
  useEffect(()=>{onhashchange=()=>setRoute(location.hash)},[]);useEffect(()=>{localStorage.cart=JSON.stringify(cart)},[cart]);
  const add=p=>setCart({...cart,[p.id]:{id:p.id,name:p.name,price:p.price,qty:Math.min((cart[p.id]?.qty||0)+1,10)}});
  const [,page='',arg='']=route.split('/'),count=Object.values(cart).reduce((a,i)=>a+i.qty,0);
  return h`<div class=bar>Cash on delivery available</div><header><div class=top><a class=logo href="#/">Happy Jewellers</a><span style=${{flex:1}}/><a href="#/track">Track order</a><a href="#/cart">Cart (${count})</a><a href="#/admin">Admin</a></div><nav>${cats.map(c=>h`<a key=${c.id} href=${'#/cat/'+c.slug}>${c.name}</a>`)}</nav></header>
  <main>${page==='cart'?h`<${Cart} cart=${cart} setCart=${setCart}/>`:page==='product'?h`<${Product} add=${add}/>`:page==='invoice'?h`<${Invoice} token=${arg}/>`:page==='track'?h`<${Track}/>`:page==='admin'?h`<${Admin} cats=${cats} reload=${reload}/>`:h`<${Shop} key=${arg} cat=${page==='cat'?arg:''} add=${add}/>`}</main>`}
ReactDOM.createRoot(document.getElementById('root')).render(h`<${App}/>`);
