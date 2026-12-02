/**
 * Couvertures tirées au hasard dans le navigateur, à chaque visite : pour chaque carte (dans l'ordre
 * affiché), une tenue au hasard, en évitant la famille et la couleur des cartes voisines
 * (celles juste avant, et celle du dessus dans une grille), et en variant les familles sur l'ensemble.
 * Les cartes viennent de CharacterCard (attribut data-couvertures : toutes les tenues du copain).
 */
import { melanger } from './melanger';

interface Choix {
  f: string;
  c: string;
  bg: string;
  src: string;
  tf: string;
  v: boolean;
}

/** Nombre de cartes par ligne (1 pour un carrousel). */
function colonnes(liste: HTMLElement[]): number {
  if (liste.length < 2) return 1;
  const top = liste[0].getBoundingClientRect().top;
  const n = liste.findIndex((el) => Math.abs(el.getBoundingClientRect().top - top) > 4);
  return n > 0 ? n : 1;
}

export function tirerCouvertures(conteneur: Element) {
  const items = [...conteneur.children] as HTMLElement[];
  const cols = colonnes(items);
  const familles: string[] = [];
  const couleurs: string[] = [];
  const vues = new Map<string, number>();
  items.forEach((item, i) => {
    const carte = item.querySelector<HTMLElement>('[data-couvertures]') ?? item.querySelector<HTMLElement>('[data-character-look]');
    let choix: Choix[] = [];
    try {
      choix = JSON.parse(carte?.dataset.couvertures ?? '[]');
    } catch {}
    const voisins = [i - 1, i - 2, i - cols, i - cols - 1, i - cols + 1].filter((j, k, a) => j >= 0 && j < i && a.indexOf(j) === k);
    const cout = (c: Choix) => {
      let s = Math.random() * 0.9;
      for (const j of voisins) {
        const proche = j === i - 1 || j === i - cols;
        if (familles[j] === c.f) s += proche ? 10 : 4;
        if (couleurs[j] === c.c) s += proche ? 3 : 1;
      }
      return s + (vues.get(c.f) ?? 0) * 0.6;
    };
    let index = Number(carte?.dataset.characterLook ?? 0);
    if (choix.length > 1) {
      const ordre = melanger(choix.map((c, k) => k)).sort((a, b) => cout(choix[a]) - cout(choix[b]));
      index = ordre[0];
      const c = choix[index];
      const portrait = carte!.querySelector<HTMLElement>('.portrait');
      const img = portrait?.querySelector('img');
      if (portrait && img) {
        portrait.style.setProperty('--c', c.bg);
        img.style.transform = c.tf;
        img.src = c.src;
      }
      carte!.dataset.characterLook = String(index);
      carte!.querySelector('.anim-badge')?.classList.toggle('is-off', !c.v);
    }
    const c = choix[index];
    familles[i] = c?.f ?? '';
    couleurs[i] = c?.c ?? '';
    if (c) vues.set(c.f, (vues.get(c.f) ?? 0) + 1);
  });
}

/**
 * Le conteneur reste invisible (CSS : [data-tirage]:not(.is-pret)) le temps de mélanger et de tirer les couvertures,
 * puis apparaît en fondu une fois les premières images prêtes : on ne voit plus les cartes changer sous ses yeux.
 */
export function reveler(conteneur: Element, nb = 8) {
  const imgs = [...conteneur.querySelectorAll('img')].slice(0, nb);
  const prets = imgs.map((img) => (img.complete ? Promise.resolve() : img.decode().catch(() => {})));
  Promise.race([Promise.all(prets), new Promise((r) => setTimeout(r, 700))]).then(() => conteneur.classList.add('is-pret'));
}
