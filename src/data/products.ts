/** Emplacements produits provisoires pour le teaser boutique. */
export interface Product {
  slug: string;
  name: string;
  price?: string;
  /** Petite remarque sous le prix (page Boutique). */
  priceNote?: string;
  image?: string;
  /** Plusieurs visuels : un tiré au hasard à chaque visite (le premier sert sans JavaScript). */
  images?: string[];
  tag?: string;
  /** Visuel entier dans son cadre (sans recadrage), ex. une carte animée. */
  fit?: 'contain';
  /** Visuel différent dans la grille de l'accueil (sinon `image`). */
  homeImage?: string;
  /** Accueil et boutique : plusieurs petites images animées en mosaïque (3 × 2) à la place du visuel. */
  homeMosaic?: string[];
  /** Page du produit (par défaut : la boutique). */
  href?: string;
  /** Page Boutique (catalogue) : présentation, ce qui est proposé, bouton. */
  description?: string;
  details?: string[];
  cta?: { label: string; href: string };
  color: import('./theme').PaletteColor;
}

export const teaserProducts: Product[] = [
  {
    slug: 'affiche-perso',
    price: 'À partir de 5 €',
    name: 'Affiche personnalisée',
    tag: 'Sur mesure',
    color: 'yellow',
    image: 'images/boutique/affiches/izi-karate.webp',
    // Une affiche de famille différente à chaque visite (sources/boutique/visuels.mjs)
    images: ['images/boutique/affiches/gaulois.webp', 'images/boutique/affiches/botefragile.webp', 'images/boutique/affiches/branquignol.webp', 'images/boutique/affiches/izi-karate.webp', 'images/boutique/affiches/ludick.webp', 'images/boutique/affiches/bouffetout.webp', 'images/boutique/affiches/gochofacho.webp', 'images/boutique/affiches/mignon.webp', 'images/boutique/affiches/beauf.webp', 'images/boutique/affiches/capdag.webp', 'images/boutique/affiches/troubadour.webp', 'images/boutique/affiches/gloriole.webp', 'images/boutique/affiches/france58.webp'],
    href: '/creer-mon-affiche',
    description:
      "Tu choisis tes copains, leur tenue, le fond et le format : l'affiche se compose sous tes yeux, puis part à l'impression en haute définition.",
    details: ['A5, A4 ou A3, en portrait ou en paysage', 'Accessoires, titre et sous-titre à ton goût', "Des modèles tout faits si t'as la flemme"],
    cta: { label: 'Créer mon affiche', href: '/creer-mon-affiche' },
  },
  {
    slug: 'affiche-bande',
    price: 'À partir de 40 €',
    priceNote: "(Oui, elle n'est pas donnée : c'est une grande affiche, faite entièrement sur mesure !)",
    name: 'Affiche « La bande »',
    color: 'green',
    image: 'images/boutique/affiche-la-bande-vignette.webp',
    href: '/boutique/affiche-la-bande',
    description:
      'Toute la Grande Armée réunie sur une seule grande affiche : les copains dans toutes leurs tenues, empilés joyeusement sur les bandes pastel.',
    details: ['Format panoramique : 70 × 35 cm, taille unique', 'Tous les copains, toutes les familles', "Assez de détails pour s'y chercher longtemps"],
    cta: { label: "Voir l'affiche", href: '/boutique/affiche-la-bande' },
  },
  {
    slug: 'gifs',
    name: 'GIF à télécharger',
    price: '',
    color: 'coral',
    image: 'images/boutique/gifs-vignette.gif',
    homeImage: 'images/boutique/gifs-vignette-accueil.gif',
    homeMosaic: ['turquet-joystick', 'dim-beauf', 'fred-france58', 'guigui-botefragile', 'lenoir-ludick', 'dauby-troubadour'].map(
      (g) => `images/gifs/apercu/${g}.webp`,
    ),
    fit: 'contain',
    href: '/boutique/gifs',
    description:
      'Les copains animés, en GIF à télécharger : à envoyer sur Messenger, WhatsApp ou ailleurs.',
    cta: { label: 'Voir les GIF', href: '/boutique/gifs' },
  },
  {
    slug: 'jeu-7-familles',
    price: '',
    name: 'Le jeu des 7 familles',
    tag: 'Le jeu',
    color: 'purple',
    image: 'images/boutique/jeu-7-familles.webp',
    description:
      "Le jeu de cartes qui a tout lancé : chaque copain dessiné dans chacune de ses familles. Il faut réunir la famille complète… et assumer qui on pioche.",
    details: ['Le jeu des 7 familles d\'origine', 'Toutes les illustrations de la bande'],
    cta: { label: 'Voir les personnages', href: '/personnages' },
  },
];
