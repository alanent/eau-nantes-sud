// L'adresse d'un fichier du jumeau, suivie de l'empreinte de son contenu : « couches/objets.json » -> « https://…/jumeau/couches/objets.json?v=x3Kf9 ».
// Une adresse avec empreinte peut rester longtemps en mémoire chez le visiteur : si le fichier change, l'adresse change. La table est écrite par app/scripts/jumeau_versions.py avant chaque mise en ligne.
// Les modules importés par leur nom (import … from "./outils.js") n'en ont pas besoin : index.html donne leur empreinte. Dans un ouvrier (Worker), ce fichier ne marche pas : lui passer l'adresse toute faite.
import TABLE, {LOT} from "./versions.js";
const ICI = new URL("./", import.meta.url).href;
export const adr = u => {
  const a = new URL(u, ICI); if (!a.href.startsWith(ICI)) return a.href;      // un autre site, ou loire.json à la racine : rien à ajouter
  const p = decodeURIComponent(a.pathname).slice(new URL(ICI).pathname.length), i = p.lastIndexOf("/") + 1;
  a.search = "?v=" + (TABLE[p.slice(0, i)]?.[p.slice(i)] || LOT); return a.href;      // fichier inconnu de la table : le numéro de toute la mise en ligne, jamais une adresse nue
};
/** Un module n'a pas pu se charger : est-ce que la page ouverte est plus vieille que le site ? Rend alors la phrase à montrer, sinon celle qu'on lui donne. « Réessayer » ne servirait à rien : seul un rechargement remet tout d'accord. */
export const excuse = async phrase => {
  try { const t = await (await fetch(ICI, {cache: "no-store"})).text(), m = t.match(/versions\.js\?v=([\w-]+)/); if (m && !import.meta.resolve("./versions.js").endsWith("=" + m[1])) return "Une nouvelle version de la maquette est en ligne : rechargez la page."; } catch { /* pas de réseau : la phrase d'origine */ }
  return phrase;
};
