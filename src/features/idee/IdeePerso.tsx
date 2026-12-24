import { useState } from 'preact/hooks';
import { commande } from '@/data/commande';
import './idee.css';

const SORTES = ['Un nouveau personnage', 'Une nouvelle famille', 'Une private joke'] as const;

/**
 * « Une idée de personnage ? » : un copain décrit le personnage, la famille ou la private joke qu'il aimerait voir.
 * Envoyé comme une commande (même Google Sheet, même e-mail) pour marcher avec le script déjà installé ;
 * avec la nouvelle version de sources/commandes/google-sheet.gs, les idées vont dans leur propre onglet.
 */
export default function IdeePerso() {
  const [prenom, setPrenom] = useState('');
  const [contact, setContact] = useState('');
  const [sorte, setSorte] = useState<string>(SORTES[0]);
  const [idee, setIdee] = useState('');
  const [envoi, setEnvoi] = useState<'' | 'envoi' | 'ok' | 'erreur'>('');
  const actif = !!commande.sheetUrl;
  const pret = prenom.trim() && idee.trim();

  const envoyer = async (e: Event) => {
    e.preventDefault();
    if (!pret || !actif) return;
    setEnvoi('envoi');
    const numero = 'IDEE-' + new Date().toISOString().slice(2, 10).replace(/-/g, '') + '-' + Math.random().toString(36).slice(2, 5).toUpperCase();
    const texte = `💡 Idée de ${prenom.trim()} : ${sorte}\n\n${idee.trim()}\n\nPour lui répondre : ${contact.trim() || '(pas de contact laissé)'}`;
    try {
      await fetch(commande.sheetUrl, {
        method: 'POST',
        mode: 'no-cors',
        headers: { 'Content-Type': 'text/plain;charset=utf-8' },
        body: JSON.stringify({
          type: 'idee',
          numero,
          prenom: prenom.trim(),
          contact: contact.trim() || '—',
          message: idee.trim(),
          sorte,
          // même forme qu'une commande : marche aussi avec l'ancien script
          affiches: [{ type: '💡 Idée : ' + sorte, titre: '—', detail: idee.trim(), format: '—', quantite: 1, lien: '' }],
          texte,
        }),
      });
      setEnvoi('ok');
    } catch {
      setEnvoi('erreur');
    }
  };

  if (envoi === 'ok') {
    return (
      <div class="idee idee--merci">
        <p class="idee__titre">Merci {prenom.trim()} !</p>
        <p class="hand idee__sous">Ton idée est partie chez {commande.destinataire}. Elle sort ses crayons…</p>
        <button
          type="button"
          class="idee__autre"
          onClick={() => {
            setIdee('');
            setEnvoi('');
          }}
        >
          Envoyer une autre idée
        </button>
      </div>
    );
  }

  return (
    <form class="idee" onSubmit={envoyer}>
      <p class="idee__titre">Une idée de personnage ?</p>
      <p class="idee__note">
        Tu ne trouves pas ton personnage, une référence ou une private joke de la bande ? Décris-la à {commande.destinataire} : elle le
        dessinera peut-être pour la prochaine fournée !
      </p>
      <div class="idee__sortes" role="radiogroup" aria-label="Ton idée">
        {SORTES.map((s) => (
          <label key={s} class={sorte === s ? 'is-on' : ''}>
            <input type="radio" name="sorte" value={s} checked={sorte === s} onChange={() => setSorte(s)} />
            {s}
          </label>
        ))}
      </div>
      <label>
        <span>Ton idée *</span>
        <textarea
          rows={4}
          required
          maxLength={1500}
          placeholder="Par ex. : Dim affalé la tête en bas, en train de dégringoler les escaliers, un verre d’absinthe à la main…"
          value={idee}
          onInput={(e) => setIdee((e.target as HTMLTextAreaElement).value)}
        />
      </label>
      <div class="idee__ligne">
        <label>
          <span>Ton prénom *</span>
          <input type="text" required maxLength={40} value={prenom} onInput={(e) => setPrenom((e.target as HTMLInputElement).value)} />
        </label>
        <label>
          <span>Téléphone ou e-mail (facultatif)</span>
          <input type="text" maxLength={80} value={contact} onInput={(e) => setContact((e.target as HTMLInputElement).value)} />
        </label>
      </div>
      <button type="submit" class="idee__btn" disabled={!pret || !actif || envoi === 'envoi'}>
        {envoi === 'envoi' ? 'Envoi…' : `Envoyer mon idée à ${commande.destinataire}`}
      </button>
      {envoi === 'erreur' && <p class="idee__alerte">Oups, l'envoi n'a pas marché. Réessaie dans un instant.</p>}
    </form>
  );
}
