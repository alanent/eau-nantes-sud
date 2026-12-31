"""Lit les phrases du film avec la voix de l'extrait A : le modèle reprend sa propre lecture de l'extrait (graine 16), là où elle s'arrête, et continue avec les phrases nouvelles. C'est donc la même lecture, au même timbre.

  python3 -I data/jumeau/atelier/garde.py seul data/jumeau/voix/env/bin/python -I cartes/jumeau/film_pro_lire.py extrait            recalcule la lecture de l'extrait et en garde les codes, si elle est identique au fichier
  … film_pro_lire.py <nom> <graine,graine…> [phrase,phrase/phrase…]      les phrases de film_pro_voix/texte.json absentes de l'extrait, d'une traite ; ou les groupes nommés, séparés par « / », chacun repris à la fin de l'extrait → data/jumeau/atelier/film/voix_film/lectures/<nom>_<graine>.wav et .json

Ensuite : film_pro_finir.py (choix, découpe, finition, contrôle). Calcul entièrement sur le Mac."""
import importlib.util, json, os, sys, time
os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"; sys.dont_write_bytecode = True
import numpy as np, soundfile as sf, mlx.core as mx
from mlx_audio.tts.utils import load
ICI = os.path.dirname(os.path.abspath(__file__)); FILM = os.path.join(os.path.dirname(os.path.dirname(ICI)), "data", "jumeau", "atelier", "film"); V = FILM + "/son/voix"; S = FILM + "/voix_film"; CODES = S + "/extrait_codes.npy"
s = importlib.util.spec_from_file_location("lire", V + "/outils/lire.py"); L = importlib.util.module_from_spec(s); s.loader.exec_module(L)      # la description « d » et le texte de l'extrait
TEMP, GRAINE, REPRISE = .7, 16, 257      # la lecture de l'extrait est gardée jusqu'à 20,56 s (257 images de 0,08 s), dans le silence qui suit « À vous de jouer. »


def lit(m, texte, graine, force=None, maxi=1500):
    """Même calcul que m.generate, avec en plus des codes imposés au début. Rend tous les codes [images, 16]."""
    c = m.config.talker_config; fin = c.codec_eos_token_id; hors = m._suppress_codec_tokens(fin); mx.random.seed(graine)
    x, _, vide = m._prepare_generation_inputs(text=texte, language="french", speaker=None, instruct=L.D["d"]); K = m.talker.make_cache(); k2 = m.talker.code_predictor.make_cache(); C = []
    if force is not None:
        q = mx.array(force.astype(np.int32)); x = mx.concatenate([x, vide + m._codec_embeds_for_tokens([q[None, :, i] for i in range(q.shape[1])])], axis=1); C = [np.array(r) for r in force]
    for _ in range(maxi):
        y, h = m.talker(x, cache=K); t = m._sample_token(y, temperature=TEMP, top_k=50, top_p=1., repetition_penalty=1.05, generated_tokens=[int(r[0]) for r in C[-64:]] or None, suppress_tokens=hors); m._reset_code_cache(k2); T = [t]
        for i in range(c.num_code_groups - 1):
            e = mx.concatenate([h[:, -1:, :], m.talker.get_input_embeddings()(t)], axis=1) if i == 0 else m.talker.code_predictor.codec_embedding[i - 1](T[-1])
            z, k2, _ = m.talker.code_predictor(e, cache=k2, generation_step=i); T.append(m._sample_token(z, temperature=TEMP, top_k=50, top_p=1.))
        x = vide + m._codec_embeds_for_tokens(T); a = mx.concatenate(T, axis=1); mx.eval(x, a)
        if int(t[0, 0]) == fin: return np.array(C)
        C.append(np.array(a)[0])
    print("pas de fin : lecture coupée", flush=True); return np.array(C)


def son(m, C): a, n = m.speech_tokenizer.decode(mx.array(C.astype(np.int32))[None]); return np.array(a[0])[:int(n[0])]


if __name__ == "__main__":
    t = time.time(); m = load(L.MODELE); print("modèle chargé", round(time.time() - t), "s", flush=True)
    if sys.argv[1] == "extrait":
        C = lit(m, L.TEXTE + L.MOTS, GRAINE, maxi=700); a = son(m, C); b, sr = sf.read(f"{V}/lectures/d_{TEMP}_{GRAINE}.wav"); print(len(C), "images ;", len(a), len(b), "échantillons ; écart au fichier :", float(np.abs(a[:min(len(a), len(b))] - b[:min(len(a), len(b))]).max()))
        assert len(a) == len(b) and np.abs(a - b).max() < .01, "la lecture recalculée n'est pas celle de l'extrait"; np.save(CODES, C); sys.exit()
    P = json.load(open(ICI + "/film_pro_voix/texte.json"))["phrases"]; D = {p["nom"]: p["texte"] for p in P}; force = np.load(CODES)[:REPRISE]; graines = [int(g) for g in sys.argv[2].split(",")]
    G = {f"{sys.argv[1]}{i + 1}": g.split(",") for i, g in enumerate(sys.argv[3].split("/"))} if len(sys.argv) > 3 else {sys.argv[1]: [p["nom"] for p in P if p["texte"] not in L.TEXTE]}; queue = "Voilà." if len(sys.argv) > 3 else "Et si ?"
    for nom, Q in G.items():
        texte = " ".join([L.TEXTE] + [D[q] for q in Q] + [queue])      # chaque groupe repart de la fin de l'extrait : sur une lecture longue, la voix monte peu à peu
        for g in graines:
            f = f"{S}/lectures/{nom}_{g}.wav"
            if os.path.exists(f): continue
            t = time.time(); C = lit(m, texte, g, force, maxi=int(len(texte) * 1.6)); a = son(m, C)[REPRISE * 1920:]; sf.write(f, a, m.sample_rate, subtype="FLOAT"); json.dump({"graine": g, "phrases": [[q, D[q]] for q in Q], "queue": queue}, open(f[:-4] + ".txt.json", "w"), ensure_ascii=False)
            print(os.path.basename(f), round(len(a) / m.sample_rate, 2), "s de voix,", round(time.time() - t), "s de calcul", flush=True); mx.clear_cache()
