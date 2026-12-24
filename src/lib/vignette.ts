import { existsSync } from 'node:fs';
import { join } from 'node:path';

/**
 * Vignette légère d'un dessin (<nom>-vignette.webp, 520 px, scripts/vignettes.py) si elle existe,
 * sinon le dessin d'origine. Pour l'affichage en petit uniquement (au moment du build, côté serveur).
 */
export function vignette(chemin: string): string {
  const v = chemin.replace(/\.png$/, '-vignette.webp');
  return v !== chemin && existsSync(join(process.cwd(), 'public', v)) ? v : chemin;
}
