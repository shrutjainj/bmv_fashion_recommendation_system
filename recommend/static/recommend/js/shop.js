const initialProducts=[
{id:1,name:"Essential T-shirt",category:"Casual",details:"Black · S, M, L, XL · Regular",price:499,stock:12},
{id:2,name:"Checked Casual Shirt",category:"College",details:"Blue checks · M, L, XL · Relaxed",price:799,stock:8},
{id:3,name:"Olive Overshirt",category:"Casual",details:"Olive · M, L, XL · Layer fit",price:899,stock:5},
{id:4,name:"Straight Fit Denim",category:"Casual",details:"Blue · 30, 32, 34, 36",price:999,stock:10},
{id:5,name:"Formal Oxford Shirt",category:"Office",details:"White · M, L, XL · Slim fit",price:899,stock:4},
{id:6,name:"Chino Trousers",category:"Office",details:"Beige · 30, 32, 34, 36",price:1099,stock:7},
{id:7,name:"After-hours Shirt",category:"Party",details:"Maroon · M, L, XL · Smart fit",price:999,stock:3},
{id:8,name:"Celebration Kurta",category:"Wedding",details:"Cream · M, L, XL",price:1499,stock:6},
{id:9,name:"Lightweight Jacket",category:"Winter",details:"Olive · M, L, XL",price:1599,stock:2}
];
let products;
try{products=JSON.parse(localStorage.getItem("mahaveerProducts"))||initialProducts}catch(e){products=initialProducts}
let activeCategory="All";
const $=id=>document.getElementById(id);
function save(){try{localStorage.setItem("mahaveerProducts",JSON.stringify(products))}catch(e){showToast("Browser storage unavailable. Export a backup.")}}
function money(n){return "₹"+Number(n).toLocaleString("en-IN")}
function render(){
 const q=$("search").value.trim().toLowerCase(),cat=$("categoryFilter").value,sort=$("sort").value;
 let list=products.filter(p=>(cat==="All"||p.category===cat)&&(activeCategory==="All"||p.category===activeCategory)&&`${p.name} ${p.category} ${p.details}`.toLowerCase().includes(q));
 if(sort==="priceLow")list.sort((a,b)=>a.price-b.price);if(sort==="priceHigh")list.sort((a,b)=>b.price-a.price);if(sort==="stock")list.sort((a,b)=>b.stock-a.stock);if(sort==="name")list.sort((a,b)=>a.name.localeCompare(b.name));
 $("productCount").textContent=products.length;$("unitCount").textContent=products.reduce((s,p)=>s+Number(p.stock),0);$("lowCount").textContent=products.filter(p=>p.stock<=3).length;
 const box=$("products");box.innerHTML="";
 if(!list.length){box.innerHTML='<div class="empty">No products found. Try another search or add a product.</div>';return}
 list.forEach(p=>{const el=document.createElement("article");el.className="product";el.innerHTML=`<div class="photo"><div><span class="hanger">♧</span><b>${escapeHtml(p.category)} wear</b><br><small>Add your own product photos in a future version</small></div></div><div class="product-body"><div class="p-title"><h3>${escapeHtml(p.name)}</h3><span class="price">${money(p.price)}</span></div><div class="meta">${escapeHtml(p.details)}</div><div class="stock ${p.stock<=3?"low":""}">${p.stock<=3?"⚠ Low stock":"✓ In stock"} · ${p.stock} unit(s)</div><div class="card-actions"><button class="smallbtn" data-edit="${p.id}">Edit stock / details</button><button class="smallbtn secondary" data-delete="${p.id}">Remove</button></div></div>`;box.appendChild(el)});
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
let toastTimer;function showToast(msg){$("toast").textContent=msg;$("toast").classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>$("toast").classList.remove("show"),2600)}
function openModal(p){$("productForm").reset();$("editId").value=p?p.id:"";$("modalTitle").textContent=p?"Edit product":"Add a product";if(p){$("name").value=p.name;$("category").value=p.category;$("details").value=p.details;$("price").value=p.price;$("stock").value=p.stock}$("modalBackdrop").classList.add("show")}
function closeModal(){$("modalBackdrop").classList.remove("show")}
document.querySelectorAll(".navbtn").forEach(b=>b.addEventListener("click",()=>{document.querySelectorAll(".navbtn").forEach(x=>x.classList.remove("active"));b.classList.add("active");activeCategory=b.dataset.category;$("categoryFilter").value="All";render()}));
["search","categoryFilter","sort"].forEach(id=>$(id).addEventListener(id==="search"?"input":"change",render));
$("addProduct").addEventListener("click",()=>openModal());$("cancel").addEventListener("click",closeModal);$("modalBackdrop").addEventListener("click",e=>{if(e.target===$("modalBackdrop"))closeModal()});
$("productForm").addEventListener("submit",e=>{e.preventDefault();const id=$("editId").value;const p={id:id?Number(id):Date.now(),name:$("name").value.trim(),category:$("category").value,details:$("details").value.trim(),price:Number($("price").value),stock:Number($("stock").value)};if(id){products=products.map(x=>x.id===Number(id)?p:x)}else products.push(p);save();render();closeModal();showToast(id?"Product updated":"Product added")});
$("products").addEventListener("click",e=>{const edit=e.target.closest("[data-edit]"),del=e.target.closest("[data-delete]");if(edit){openModal(products.find(p=>p.id===Number(edit.dataset.edit)))}if(del){const p=products.find(p=>p.id===Number(del.dataset.delete));if(confirm(`Remove "${p.name}" from this browser catalogue?`)){products=products.filter(x=>x.id!==p.id);save();render();showToast("Product removed")}}});
$("export").addEventListener("click",()=>{const blob=new Blob([JSON.stringify(products,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="mahaveer-inventory-backup.json";a.click();URL.revokeObjectURL(a.href);showToast("Inventory backup exported")});
$("print").addEventListener("click",()=>window.print());
render();
