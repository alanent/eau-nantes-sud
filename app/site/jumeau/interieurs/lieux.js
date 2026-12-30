// Les lieux marquants, modelés à part : un fichier par lieu, dans lieux/, chargé seulement quand on y entre.
import {adr} from "../adresses.js";
export async function lieu(l, ctx) { const m = await import(adr(`interieurs/lieux/${l.cle}.js`)); return m.default(l, ctx); }
