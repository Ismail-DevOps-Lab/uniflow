const $ = id => document.getElementById(id);
const types = {
  etudiants: {titre:"Étudiants", objet:"un étudiant", champs:[
    ["matricule","Matricule"],["nom","Nom"],["prenom","Prénom"],
    ["email","E-mail","email"],["date_naissance","Naissance","date"]]},
  formations: {titre:"Formations", objet:"une formation", champs:[
    ["code","Code"],["nom","Formation"],["description","Description"],
    ["duree_mois","Durée (mois)","number"],["capacite","Capacité","number"]]},
  inscriptions: {titre:"Inscriptions", objet:"une inscription", champs:[
    ["etudiant_id","Étudiant","etudiants"],["formation_id","Formation","formations"],
    ["statut","Statut","statut"]]}
};
const statuts = {ACTIVE:"Active",ANNULEE:"Annulée",TERMINEE:"Terminée"};
let data = {etudiants:[],formations:[],inscriptions:[]};
let vue = "etudiants", edition = null;

function element(tag, texte) {
  const el = document.createElement(tag);
  if (texte != null) el.textContent = texte;
  return el;
}

async function api(route, method = "GET", valeurs) {
  const r = await fetch("/api/" + route, {
    method, headers: {"Content-Type":"application/json"}, body: JSON.stringify(valeurs)
  });
  if (r.status === 204) return;
  const json = await r.json();
  if (r.ok) return json;
  if (Array.isArray(json.detail)) {
    const champ = json.detail[0].loc.at(-1);
    const nom = types[vue].champs.find(c => c[0] === champ)?.[1] || champ;
    throw Error("Vérifiez le champ « " + nom + " ».");
  }
  throw Error(json.detail || "La demande a échoué.");
}

function libelle(type, id) {
  if (type === "statut") return statuts[id];
  const e = data[type].find(x => x.id === id);
  if (!e) return "—";
  return type === "etudiants" ? e.prenom+" "+e.nom+" · "+e.matricule : e.nom+" · "+e.code;
}

function afficherLignes() {
  const champs = types[vue].champs;
  const entete = element("tr");
  for (const [, label] of [...champs, ["", "Actions"]]) entete.append(element("th",label));
  $("head").replaceChildren(entete);
  const recherche = $("search").value.trim().toLowerCase();
  const f = Number($("filter").value);
  const inscrits = new Set(data.inscriptions.filter(i => i.formation_id===f && i.statut==="ACTIVE").map(i=>i.etudiant_id));
  $("rows").replaceChildren();
  for (const x of data[vue]) {
    if (f && vue === "etudiants" && !inscrits.has(x.id)) continue;
    if (f && vue === "inscriptions" && f !== x.formation_id) continue;
    const valeurs = champs.map(([key,,type]) =>
      type === "statut" || Object.hasOwn(data,type) ? libelle(type,x[key]) : x[key]);
    if (!valeurs.join(" ").toLowerCase().includes(recherche)) continue;
    const ligne = element("tr");
    valeurs.forEach(v => ligne.append(element("td",v)));
    const actions = element("td");
    const modifier = element("button","Modifier");
    modifier.onclick = () => ouvrir(x);
    const supprimer = element("button","Supprimer");
    supprimer.onclick = async () => {
      if (!confirm("Supprimer cet élément ?")) return;
      try { await api(vue+"/"+x.id,"DELETE"); await charger(); }
      catch(e) { alert(e.message); }
    };
    actions.append(modifier,supprimer);
    ligne.append(actions);
    $("rows").append(ligne);
  }
  $("empty").textContent = $("rows").childElementCount ? "" :
    data[vue].length ? "Aucun résultat pour ce filtre." : "Ajoutez votre première fiche pour commencer.";
}

function afficher() {
  $("stats").replaceChildren();
  for (const [key,cfg] of Object.entries(types)) {
    const bouton = element("button",cfg.titre);
    bouton.append(element("strong",data[key].length));
    bouton.setAttribute("aria-pressed",String(key===vue));
    bouton.onclick = () => {
      vue=key; $("search").value=""; $("filter").value=""; afficher();
    };
    $("stats").append(bouton);
  }
  $("title").textContent = types[vue].titre;
  $("filter").hidden = vue==="formations";
  const actuel = $("filter").value;
  $("filter").replaceChildren(new Option("Toutes les formations",""));
  for (const f of data.formations) $("filter").add(new Option(libelle("formations",f.id),f.id));
  $("filter").value = actuel;
  afficherLignes();
}

async function charger() {
  try {
    const keys = Object.keys(types);
    const listes = await Promise.all(keys.map(k=>api(k)));
    data = Object.fromEntries(keys.map((key,i)=>[key,listes[i]]));
    const nb = data.inscriptions.filter(i=>i.statut==="ACTIVE").length;
    $("info").textContent = nb + (nb===1 ? " inscription active" : " inscriptions actives") +
      " · " + data.formations.reduce((n,f)=>n+f.capacite,0)+" places au total";
    afficher();
  } catch(e) { $("info").textContent="Actualisation impossible. "+e.message; }
}

function ouvrir(fiche = null) {
  if (vue==="inscriptions" && (!data.etudiants.length || !data.formations.length)) {
    alert("Ajoutez d’abord un étudiant et une formation."); return;
  }
  edition = fiche?.id;
  $("modal-title").textContent = (edition?"Modifier ":"Ajouter ") + types[vue].objet;
  $("error").textContent = "";
  $("fields").replaceChildren();
  for (const [key,label,type] of types[vue].champs) {
    const wrapper = element("label",label);
    const choix = type==="statut" || Object.hasOwn(data,type);
    const input = element(choix?"select":"input");
    input.name=key;
    input.required=key!=="description";
    if (choix) {
      const ids = type==="statut"?Object.keys(statuts):data[type].map(x=>x.id);
      for (const id of ids) input.add(new Option(libelle(type,id),id));
    } else {
      input.type=type||"text";
      if (type==="number") input.min="1";
    }
    if (fiche) input.value=fiche[key];
    wrapper.append(input);
    $("fields").append(wrapper);
  }
  $("modal").showModal();
}

$("form").onsubmit = async event => {
  event.preventDefault();
  const values = Object.fromEntries(new FormData(event.target));
  for (const [key,,type] of types[vue].champs) {
    if (key.endsWith("_id") || type==="number") values[key]=Number(values[key]);
  }
  $("save").disabled=true;
  try {
    await api(vue+(edition?"/"+edition:""),edition?"PUT":"POST",values);
    $("modal").close();
    $("search").value=""; $("filter").value="";
    await charger();
  } catch(e) { $("error").textContent=e.message; }
  finally { $("save").disabled=false; }
};
$("search").oninput=afficherLignes;
$("filter").onchange=afficherLignes;
$("add").onclick=()=>ouvrir();
$("cancel").onclick=()=>$("modal").close();
charger();
