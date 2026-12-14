// @ts-check
import { defineConfig } from 'astro/config';

import preact from '@astrojs/preact';

// GitHub Pages : SITE et BASE_PATH sont injectés par le workflow de déploiement
// (.github/workflows/deploy.yml). En local, le site tourne à la racine "/".
export default defineConfig({
  site: process.env.SITE ?? 'http://localhost:4321',
  base: process.env.BASE_PATH ?? '/',
  trailingSlash: 'ignore',
  integrations: [preact()],
  // Pas de barre d'outils Astro en local : elle cachait les liens du bas de page.
  devToolbar: { enabled: false },
  vite: {
    build: {
      // Polices principales (latin) intégrées dans la feuille de style : le texte s'affiche tout de suite
      // avec la bonne police à chaque page, sans clignotement le temps que le fichier de police arrive.
      assetsInlineLimit: (fichier) => (/(anton-latin-400|dm-sans-latin-wght|kalam-latin-700)-normal\.woff2$/.test(fichier) ? true : undefined),
    },
  },
});