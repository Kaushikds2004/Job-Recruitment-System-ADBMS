function openModal(id){document.getElementById(id).classList.add("show")}
function closeModal(id){document.getElementById(id).classList.remove("show")}
window.addEventListener("click",function(e){
    document.querySelectorAll(".modal.show").forEach(function(m){
        if(e.target===m)m.classList.remove("show");
    });
});
function confirmDelete(){return confirm("Are you sure you want to delete this record?");}
setTimeout(function(){
    document.querySelectorAll(".alert").forEach(function(a){a.style.display="none"});
},4000);
