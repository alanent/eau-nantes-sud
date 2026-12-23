// Les lieux marquants, modelés à part : un fichier par lieu, dans lieux/, chargé seulement quand on y entre.
const VER = "?v=" + (new URL(import.meta.url).searchParams.get("v") || 1), FICHIER = {};
export async function lieu(l, ctx) { const m = await import("./lieux/" + (FICHIER[l.cle] || l.cle) + ".js" + (VER === "?v=1" ? "" : VER)); return m.default(l, ctx); }
