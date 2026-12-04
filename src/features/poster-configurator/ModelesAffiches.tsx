/**
 * « T'as la flemme ? » : affiches toutes faites, une par famille (sources/affiches/familles.py),
 * à commander telles quelles. Discret : une petite bulle sous le configurateur ouvre une fenêtre
 * (le but de la page reste de créer son affiche).
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import { encodeRecette, type Recette, type PrintFormat } from '../commande/recette';
import { ajouterAuPanier } from '../commande/panier';
import { FORMATS } from './types';
import animees from '@/data/affiches-animees.json';
import './modeles.css';

interface Calque {
  src: string;
  x: number;
  y: number;
  w: number;
  h: number;
  z: number;
  flip: boolean;
}
interface Animee {
  fond: string;
  videos: (Calque & { slug: string })[];
  /** Copains fixes, objets et accessoires, à leur profondeur (un copain fixe devant un animé reste devant). */
  calques?: Calque[];
}
const ANIMEES = animees as Record<string, Animee>;

/** Affiche toute faite + bouton ▶︎ : les copains qui ont une vidéo s'animent à leur place (scripts/affiches-animees.py). */
function Affiche({ m, base, joue, onJoue, lazy }: { m: Modele; base: string; joue: boolean; onJoue: (v: boolean) => void; lazy?: boolean }) {
  const a = m.kind === 'famille' ? ANIMEES[m.id] : undefined;
  const alt = `Affiche toute faite : ${m.kind === 'famille' ? `famille ${m.name}` : `${m.name} dans toutes ses familles`}`;
  return (
    <div class={`affiche-anim ${joue && a ? 'is-joue' : ''}`}>
      <img src={m.preview} alt={alt} width={1400} height={990} loading={lazy ? 'lazy' : undefined} decoding="async" />
      {a && joue && (
        <div class="affiche-anim__scene" aria-hidden="true">
          <img class="affiche-anim__fond" src={base + a.fond} alt="" />
          {[...(a.calques ?? []), ...a.videos].map((v) => (
            <img
              key={v.src}
              class="affiche-anim__perso"
              src={base + v.src}
              alt=""
              style={{ left: `${v.x}%`, top: `${v.y}%`, width: `${v.w}%`, height: `${v.h}%`, zIndex: v.z, transform: v.flip ? 'scaleX(-1)' : undefined }}
            />
          ))}
        </div>
      )}
      {a && (
        <button type="button" class="affiche-anim__btn" onClick={() => onJoue(!joue)} aria-pressed={joue}>
          {joue ? '❚❚ Pause' : '▶︎ Animer'}
        </button>
      )}
    </div>
  );
}

export interface Modele {
  id: string;
  /** Affiche d'une famille, ou d'un copain dans toutes ses tenues. */
  kind: 'famille' | 'copain';
  /** Nom de la famille, ou prénom du copain. */
  name: string;
  /** Couleur des cartes de la famille (ou couleur d'accent pour un copain). */
  color: string;
  /** Aperçu (chemin avec base). */
  preview: string;
  recette: Recette;
}

export default function ModelesAffiches({ modeles }: { modeles: Modele[] }) {
  const [kind, setKind] = useState<Modele['kind']>('famille');
  const liste = modeles.filter((m) => m.kind === kind);
  const [id, setId] = useState(modeles[0]?.id);
  const [format, setFormat] = useState<PrintFormat>('A4');
  const [ajoute, setAjoute] = useState(false);
  // Bulle « Ajoutée au panier » (comme dans le configurateur) : disparaît toute seule
  useEffect(() => {
    if (!ajoute) return;
    const t = setTimeout(() => setAjoute(false), 5000);
    return () => clearTimeout(t);
  }, [ajoute]);
  const [ouvert, setOuvert] = useState(false);
  // Affiche animée en cours (id du modèle) : s'arrête dès qu'on change de modèle
  const [joue, setJoue] = useState<string | null>(null);
  // Arrivée depuis une affiche toute faite (accueil : …/creer-mon-affiche?modele=<famille>) : fenêtre ouverte sur ce modèle
  useEffect(() => {
    const voulu = new URLSearchParams(location.search).get('modele');
    const m = voulu && modeles.find((x) => x.id === voulu);
    if (!m) return;
    setKind(m.kind);
    setId(m.id);
    setOuvert(true);
  }, []);
  // Lien « Retoucher ce modèle » : seulement pour Elora (page ouverte avec ?retouche)
  const [admin, setAdmin] = useState(false);
  useEffect(() => setAdmin(new URLSearchParams(location.search).has('retouche')), []);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = dialog.current;
    if (!d) return;
    if (ouvert && !d.open) d.showModal();
    if (!ouvert && d.open) d.close();
  }, [ouvert]);
  const modele = liste.find((m) => m.id === id) ?? liste[0] ?? modeles[0];
  // Téléphone / tablette : on fait glisser les affiches (le menu déroulant reste sur ordinateur)
  const swipe = useRef<HTMLUListElement>(null);
  const idx = Math.max(0, liste.findIndex((m) => m.id === modele?.id));
  // Défilement en boucle : copie de la dernière affiche avant la première et de la première après la dernière ;
  // arrivé sur une copie, on saute (sans animation) sur la vraie, ce qui donne une boucle sans fin.
  const boucle = liste.length > 1;
  const cases = boucle ? [liste[liste.length - 1], ...liste, liste[0]] : liste;
  const decal = boucle ? 1 : 0;
  useEffect(() => {
    const el = swipe.current;
    if (!el || !ouvert) return;
    const cible = (idx + decal) * el.clientWidth;
    if (Math.abs(el.scrollLeft - cible) > 4) el.scrollTo({ left: cible, behavior: 'instant' as ScrollBehavior });
  }, [ouvert, kind]);
  const arret = useRef<ReturnType<typeof setTimeout>>();
  const onSwipe = () => {
    const el = swipe.current;
    if (!el) return;
    const w = el.clientWidth;
    const i = Math.round(el.scrollLeft / w);
    const n = liste.length;
    const m = liste[(((i - decal) % n) + n) % n];
    if (m && m.id !== modele?.id) choisir(m.id);
    clearTimeout(arret.current);
    if (boucle && (i === 0 || i === n + 1)) {
      arret.current = setTimeout(() => {
        el.scrollTo({ left: (i === 0 ? n : 1) * w, behavior: 'instant' as ScrollBehavior });
      }, 120);
    }
  };
  const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
  if (!modele) return null;

  const choisir = (v: string) => {
    setId(v);
    setJoue(null);
    setAjoute(false);
  };
  const changerKind = (k: Modele['kind']) => {
    setKind(k);
    setId(modeles.find((m) => m.kind === k)?.id);
    setAjoute(false);
  };

  return (
    <div class="flemme">
      <button type="button" class="flemme__bulle" onClick={() => setOuvert(true)} aria-haspopup="dialog">
        <span class="flemme__question hand">T'as la flemme de créer ton affiche ?</span>
        <span class="flemme__action">
          Voir les modèles
          <svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" /></svg>
        </span>
      </button>
      <dialog
        ref={dialog}
        class="flemme__dialog"
        aria-labelledby="modeles-titre"
        onClose={() => setOuvert(false)}
        onClick={(e) => e.target === dialog.current && setOuvert(false)}
      >
    <section class="modeles" style={{ '--c': modele.color }}>
      <button type="button" class="modeles__close" onClick={() => setOuvert(false)} aria-label="Fermer">
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" /></svg>
      </button>
      <div class="modeles__head">
        <p class="modeles__flemme hand">T'as la flemme de créer ton affiche ?</p>
        <h2 class="modeles__titre" id="modeles-titre">
          Choisis un modèle tout fait
        </h2>
      </div>

      <div class="modeles__body">
        <div class="modeles__controls">
          <div class="modeles__kinds" role="tablist" aria-label="Type d'affiche">
            {(['famille', 'copain'] as const).map((k) => (
              <button key={k} type="button" role="tab" aria-selected={kind === k} class={kind === k ? 'is-on' : ''} onClick={() => changerKind(k)}>
                {k === 'famille' ? 'Une famille' : 'Un copain'}
              </button>
            ))}
          </div>

          <label class="modeles__field modeles__field--liste">
            <span>{kind === 'famille' ? 'Famille' : 'Copain (toutes ses tenues)'}</span>
            <select value={modele.id} onChange={(e) => choisir((e.target as HTMLSelectElement).value)}>
              {liste.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.kind === 'famille' ? `Famille ${m.name}` : m.name}
                </option>
              ))}
            </select>
          </label>

          <div class="modeles__field">
            <span>Format</span>
            <div class="modeles__formats" role="radiogroup" aria-label="Format">
              {FORMATS.map((f) => (
                <button
                  key={f.id}
                  type="button"
                  role="radio"
                  aria-checked={format === f.id}
                  class={format === f.id ? 'is-on' : ''}
                  onClick={() => {
                    setFormat(f.id as PrintFormat);
                    setAjoute(false);
                  }}
                  title={f.size}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          <button
            type="button"
            class="modeles__cart"
            onClick={() => {
              ajouterAuPanier(modele.recette, format);
              setAjoute(true);
            }}
          >
            Ajouter au panier
          </button>
          {ajoute && (
            <div class="pc__added pc__added--haut" role="status">
              <span class="pc__added-icone" aria-hidden="true">✓</span>
              <span>Ajoutée au panier</span>
              <a href={`${base}panier`}>Voir</a>
              <button type="button" onClick={() => setAjoute(false)} aria-label="Fermer">×</button>
            </div>
          )}
        </div>

        {admin && (
          <a class="modeles__retouche" href={`${base}creer-mon-affiche?retouche=${modele.id}&r=${encodeRecette(modele.recette)}`}>
            ✎ Retoucher ce modèle
          </a>
        )}
        <div class="modeles__swipe-wrap">
          <ul class="modeles__swipe" ref={swipe} onScroll={onSwipe} aria-label={kind === 'famille' ? 'Familles : fais glisser' : 'Copains : fais glisser'}>
            {cases.map((m, i) => (
              <li key={`${m.id}-${i}`} aria-hidden={boucle && (i === 0 || i === cases.length - 1) ? 'true' : undefined}>
                {ouvert && (
                  <Affiche
                    m={m}
                    base={base}
                    lazy
                    joue={joue === m.id && i === idx + decal}
                    onJoue={(v) => setJoue(v ? m.id : null)}
                  />
                )}
                <span>{m.kind === 'famille' ? `Famille ${m.name}` : m.name}</span>
              </li>
            ))}
          </ul>
          <p class="modeles__swipe-hint hand">
            ← Glisse pour voir les autres modèles →
          </p>
        </div>
        <figure class="modeles__preview">
          {ouvert && <Affiche m={modele} base={base} joue={joue === modele.id} onJoue={(v) => setJoue(v ? modele.id : null)} />}
        </figure>
      </div>
    </section>
      </dialog>
    </div>
  );
}
