// Construit les diapositives. Les animations sont ajoutées ensuite par animer.ps1.
// Nom d'un objet animé : "nom|ordre|c ou a|effet" (c = au clic, a = tout seul).
const path = require('path')
const pptxgen = require('pptxgenjs')
const { applyTheme } = require(process.env.SKILL_PPTX + '/scripts/apply_theme.js')

const THEME = {
  name: 'Avatar administratif', headFontFace: 'Segoe UI Semibold', bodyFontFace: 'Segoe UI',
  colors: { dk1: '0F343B', lt1: 'FBFDFC', dk2: '14505A', lt2: 'E3EFED', accent1: 'FFD233', accent2: '17654A', accent3: '9C1F34', accent4: '466064', accent5: '8FB3B5', accent6: '0B2B31', hlink: '14505A', folHlink: '466064' },
}
const p = new pptxgen()
p.layout = 'LAYOUT_WIDE'
p.title = 'Avatar administratif'
p.author = 'Marouane Mounir, Abdelali Saadli, Muhammad Irfan Wahyudi, Abdellah Khaiy'
p.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace }
const C = p.SchemeColor
const ENCRE = C.text1, PAPIER = C.background1, PROFOND = C.text2, MENTHE = C.background2
const JAUNE = C.accent1, VERT = C.accent2, ROUGE = C.accent3, GRIS = C.accent4, DOUX = C.accent5, NUIT = C.accent6
const img = (n) => path.join(__dirname, 'images', n)

const titre = (color, o = {}) => ({ placeholder: { options: { name: 'title', type: 'title', x: 0.7, y: 0.42, w: 11, h: 0.8, margin: 0, fontSize: 34, bold: false, color, align: 'left', valign: 'middle', ...o }, text: '' } })
p.defineSlideMaster({ title: 'Couverture', background: { color: NUIT }, objects: [titre(PAPIER, { y: 1.55, w: 6.9, h: 1.95, fontSize: 60, valign: 'top' })] })
p.defineSlideMaster({ title: 'Clair', background: { color: MENTHE }, objects: [titre(ENCRE)], slideNumber: { x: 12.03, y: 6.75, w: 0.6, h: 0.3, fontSize: 12, color: GRIS, align: 'right', margin: 0 } })
p.defineSlideMaster({ title: 'Sombre', background: { color: NUIT }, objects: [titre(PAPIER)], slideNumber: { x: 12.03, y: 6.75, w: 0.6, h: 0.3, fontSize: 12, color: DOUX, align: 'right', margin: 0 } })

let s
const page = (masterName, sectionTitle, t, notes) => {
  s = p.addSlide({ masterName, sectionTitle })
  s.addText(t, { placeholder: 'title' })
  s.addNotes(notes)
  if (masterName !== 'Couverture') s.addImage({ path: img('arche.png'), x: 11.95, y: 0.3, w: 0.68, h: 0.961, objectName: '!!arche', altText: 'L’avatar dans son arche' })
}
const txt = (t, x, y, w, h, o = {}, nom = 'Texte') => s.addText(t, { x, y, w, h, margin: 0, isTextBox: true, fontSize: 18, color: ENCRE, align: 'left', valign: 'top', objectName: nom, ...o })
const boite = (x, y, w, h, fill, o = {}, nom = 'Panneau') => s.addShape(p.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, objectName: nom, ...o })
const fleche = (x, y, w, h, color, nom = 'Flèche') => s.addShape(p.ShapeType.line, { x, y, w, h, line: { color, width: 2.25, endArrowType: 'triangle' }, objectName: nom })

// Les cinq couches du sujet, rappelées en bas des diapositives 5 à 9
const COUCHES = ['Perception', 'Génératif', 'Agentique', 'Comportement', 'Avatar 3D']
const fil = (actives, sombre) => COUCHES.forEach((e, i) => s.addText(e, {
  shape: p.ShapeType.homePlate, x: 0.7 + i * 1.56, y: 6.68, w: 1.5, h: 0.36, margin: 0, fontSize: 12, align: 'center', valign: 'middle', objectName: '!!etape' + i,
  fill: { color: actives.includes(i) ? JAUNE : sombre ? PROFOND : PAPIER }, color: actives.includes(i) ? ENCRE : sombre ? DOUX : GRIS, fontFace: actives.includes(i) ? '+mj-lt' : '+mn-lt',
}))

p.addSection({ title: 'Le projet' })
// 1
page('Couverture', 'Le projet', 'Avatar administratif', `[0:00, environ 12 s]
Bonjour. Nous vous présentons l'avatar administratif : un avatar 3D qui vérifie votre dossier avant le guichet.
Tous les documents que vous allez voir sont fictifs.`)
s.addImage({ path: img('enset.png'), x: 0.7, y: 0.55, w: 1.55, h: 0.631, objectName: 'Logo ENSET', altText: 'Logo de l’ENSET Mohammedia', rounding: false })
txt('Un avatar 3D qui vérifie votre dossier avant le guichet', 0.7, 3.62, 6.2, 0.85, { fontSize: 24, color: DOUX }, 'Sous-titre|1|a|flotte')
txt([{ text: 'Marouane Mounir', options: { breakLine: true } }, { text: 'Abdelali Saadli', options: { breakLine: true } }, { text: 'Muhammad Irfan Wahyudi', options: { breakLine: true } }, { text: 'Abdellah Khaiy' }], 0.7, 4.72, 6.2, 1.35, { fontSize: 18, color: PAPIER, fontFace: '+mj-lt' }, 'Membres|2|a|flotte')
txt('Module Systèmes décisionnels, encadré par la Pre. Asmae Ouhmida', 0.7, 6.4, 7, 0.35, { fontSize: 16, color: DOUX }, 'Module|3|a|fondu')
s.addImage({ path: img('arche.png'), x: 8.02, y: 1.02, w: 4.585, h: 6.48, objectName: '!!arche', altText: 'L’avatar 3D dans une arche' })

// 2
page('Clair', 'Le projet', 'Une seule erreur, et il faut revenir au guichet', `[0:12, environ 25 s, 3 clics]
Vous arrivez au guichet, et votre carte d'identité est expirée. Il faut revenir.
[clic] Ou bien il manque une pièce, ici le timbre de cinq cents dirhams.
[clic] Ou encore, le nom n'est pas écrit pareil sur deux documents.
[clic] Notre avatar trouve ces erreurs avant le déplacement.`)
const colonne = (i) => 0.7 + i * 4.115
{
  const w = 3.7, h = 2.387, y = 1.75
  s.addImage({ path: img('carte.jpg'), x: colonne(0), y, w, h, objectName: '!!carte', altText: 'Carte d’identité fictive, valable jusqu’au 12/03/2024' })
  s.addShape(p.ShapeType.roundRect, { x: colonne(0) + w * 0.043, y: y + h * 0.835, w: w * 0.195, h: h * 0.072, rectRadius: 0.03, fill: { color: JAUNE, transparency: 45 }, line: { color: ROUGE, width: 2 }, objectName: 'Date encadrée|1|a|balayage' })
  const t = (i, a, b, n, k) => { txt(a, colonne(i), 4.4, w, 0.45, { fontSize: 24, fontFace: '+mj-lt' }, `${a}|${n}|${k}|flotte`); txt(b, colonne(i), 4.88, w, 0.6, { fontSize: 18, color: GRIS }, `Détail ${i + 1}|${n}|${k}|flotte`) }
  t(0, 'Date dépassée', 'La carte n’est plus valable', 1, 'a')
  s.addText('Timbre de 500 DH ?', { shape: p.ShapeType.roundRect, x: colonne(1), y, w, h, rectRadius: 0.12, fill: { color: MENTHE }, line: { color: ROUGE, width: 2.25, dashType: 'dash' }, fontSize: 20, color: ROUGE, align: 'center', valign: 'middle', objectName: 'Timbre absent|2|c|fondu' })
  t(1, 'Pièce oubliée', 'Le timbre électronique manque', 2, 'c')
  const hc = w * 325 / 1240
  s.addImage({ path: img('nom-carte.jpg'), x: colonne(2), y, w, h: hc, objectName: 'Nom sur la carte|3|c|fondu', altText: 'Carte au nom de MODELE' })
  s.addImage({ path: img('nom-formulaire.jpg'), x: colonne(2), y: y + h - hc, w, h: hc, objectName: 'Nom sur le formulaire|3|c|fondu', altText: 'Formulaire au nom de EXEMPLE' })
  s.addText('≠', { shape: p.ShapeType.ellipse, x: colonne(2) + 2.75, y: y + h / 2 - 0.3, w: 0.6, h: 0.6, margin: 0, fill: { color: ROUGE }, color: PAPIER, fontSize: 24, align: 'center', valign: 'middle', objectName: 'Différent|3|c|zoom' })
  t(2, 'Nom différent', 'Les noms ne correspondent pas', 3, 'c')
  s.addText('Notre avatar trouve ces erreurs avant le déplacement', { shape: p.ShapeType.roundRect, x: 0.7, y: 5.75, w: 11.93, h: 0.72, rectRadius: 0.12, fill: { color: PROFOND }, color: PAPIER, fontSize: 22, fontFace: '+mj-lt', align: 'center', valign: 'middle', objectName: 'Notre réponse|4|c|balayage' })
}

// 3
page('Sombre', 'Le projet', 'L’avatar montre l’erreur du doigt', `[0:37, environ 20 s, aucun clic. L'extrait et les textes avancent tout seuls, sans son]
Voici l'application. Nous avons déposé trois documents.
L'avatar annonce que le dossier est incomplet, puis il montre la date dépassée.
Il montre ensuite la pièce qui manque.
Enfin, il dit quoi corriger. On peut lui parler sans cliquer, et il répond à la voix.`)
s.addShape(p.ShapeType.rect, { x: 0.7, y: 1.65, w: 8.4, h: 4.725, fill: { color: PROFOND }, objectName: 'Place de la vidéo' })
;[['Il voit', 'La date est dépassée', 1, 'v'], ['Il montre', 'Le timbre manque', 2, 'v'], ['Il explique', 'Quoi corriger, à la voix', 3, 'v']].forEach(([a, b, n, k], i) => {
  txt(a, 9.55, 1.95 + i * 1.5, 3.1, 0.5, { fontSize: 28, color: JAUNE, fontFace: '+mj-lt' }, `${a}|${n}|${k}|flotte`)
  txt(b, 9.55, 2.48 + i * 1.5, 3.1, 0.4, { fontSize: 18, color: PAPIER }, `Détail ${i + 1}|${n}|${k}|flotte`)
})

p.addSection({ title: 'Comment ça marche' })
// 4
page('Clair', 'Comment ça marche', 'Notre architecture suit les cinq couches du sujet', `[0:57, environ 26 s, 2 clics]
Notre projet suit les cinq couches demandées.
[clic] La perception écoute et lit les documents. L'intelligence générative comprend et rédige. L'agent enchaîne les outils et vérifie. Puis chaque phrase reçoit une expression et un geste, et l'avatar parle.
[clic] En jaune, les modèles que nous avons entraînés. Et aucun document n'est envoyé en ligne.`)
{
  // Où tourne chaque outil : sur notre PC, entraîné par nous (sur notre PC aussi), ou en ligne
  const PC = PAPIER, NOUS = JAUNE, LIGNE = DOUX
  const RANGS = [
    ['Utilisateur', [['Voix', PC], ['Texte', PC], ['Photos de documents', PC]]],
    ['Perception & Deep Learning', [['Whisper (Groq)', LIGNE], ['PP-OCRv6', PC], ['EfficientNet-B0 + TF-IDF', NOUS], ['LayoutLMv3', NOUS]]],
    ['Intelligence générative', [['gpt-oss-120b (Groq)', LIGNE], ['RAG : E5 et fiches', PC], ['Mémoire de 3 échanges', PC]]],
    ['Intelligence agentique', [['LangGraph', PC], ['10 outils', PC], ['Règles', PC], ['Validation humaine', PC]]],
    ['Génération du comportement', [['Parole', PC], ['Expression', PC], ['Geste', PC], ['Zone à montrer', PC]]],
    ['Avatar 3D interactif', [['Voix (Mistral)', LIGNE], ['Lèvres', PC], ['Animations', PC], ['Résultats affichés', PC]]],
  ]
  const pastille = (t, x, y, w, h, f, nom) => s.addText(t, { shape: p.ShapeType.roundRect, rectRadius: 0.1, x, y, w, h, margin: 0, fill: { color: f }, color: ENCRE, fontSize: 16, align: 'center', valign: 'middle', objectName: nom })
  RANGS.forEach(([couche, outils], i) => {
    const y = 1.5 + i * 0.75
    s.addText(i ? `${i}   ${couche}` : couche, { shape: p.ShapeType.homePlate, x: 0.7, y, w: 3.95, h: 0.62, margin: 10, wrap: false, fill: { color: i ? PROFOND : GRIS }, color: PAPIER, fontSize: 17, fontFace: '+mj-lt', align: 'left', valign: 'middle', objectName: i ? `!!etape${i - 1}` : 'Utilisateur' })
    let x = 4.78
    outils.forEach(([t, f], k) => {
      const w = 0.4 + t.length * 0.105
      pastille(t, x, y + 0.06, w, 0.5, f, `${t}|${i + 1}|${k ? 's' : i ? 'a' : 'c'}|balayage`)
      x += w + 0.12
    })
    if (!i) s.addImage({ path: img('carte.jpg'), x: x + 0.03, y, w: 0.961, h: 0.62, objectName: '!!carte', altText: 'Carte d’identité fictive' })
  })
  ;[['Entraîné par nous', NOUS, 0.7], ['Sur notre PC', PC, 3.35], ['En ligne : aucun document envoyé', LIGNE, 5.55]].forEach(([t, f, x], i) => {
    s.addShape(p.ShapeType.roundRect, { x, y: 6.3, w: 0.36, h: 0.3, rectRadius: 0.06, fill: { color: f }, line: { color: GRIS, width: 0.75 }, objectName: `Couleur ${i + 1}|7|${i ? 's' : 'c'}|fondu` })
    txt(t, x + 0.48, 6.25, i === 2 ? 5 : 2.1, 0.4, { fontSize: 16, fontFace: '+mj-lt', valign: 'middle' }, `Légende ${i + 1}|7|s|fondu`)
  })
}

// 5
page('Clair', 'Comment ça marche', 'Architecture technique : un site et un serveur', `[1:23, environ 25 s, 2 clics]
Côté technique, le site est en React, avec Three.js pour l'avatar. Il parle à un serveur FastAPI, où LangGraph conduit le parcours.
[clic] Seuls la voix et du texte passent en ligne.
[clic] Nos modèles sont entraînés sur Colab avec PyTorch. Ensuite, ONNX les fait tourner sans carte graphique.`)
fil([], false)
{
  const logo = (f, x, y, t, nom) => s.addImage({ path: img(`logos/${f}.png`), x, y, w: t, h: t, objectName: nom, altText: `Logo ${f}` })
  const deux = (a, b, x, y, w, ca, cb, nom) => txt([{ text: a, options: { fontSize: 18, fontFace: '+mj-lt', color: ca, breakLine: true } }, { text: b, options: { fontSize: 14, color: cb } }], x, y, w, 0.6, { valign: 'middle' }, nom)
  const carte = (x, w, fond, titre, lieu, pas, dec, lignes) => {
    const gris = fond === DOUX ? ENCRE : GRIS
    boite(x, 1.5, w, 3.3, fond, {}, `Panneau ${titre}|${pas}|${dec}|flotte`)
    txt([{ text: titre, options: { fontSize: 22, fontFace: '+mj-lt', color: ENCRE, breakLine: true } }, { text: lieu, options: { fontSize: 14, color: gris } }], x + 0.25, 1.64, w - 0.4, 0.72, {}, `${titre}|${pas}|s|flotte`)
    lignes.forEach(([f, a, b], i) => {
      const y = 2.56 + i * 0.72
      if (fond === DOUX) boite(x + 0.25, y + 0.04, 0.52, 0.52, PAPIER, { rectRadius: 0.08 }, `Fond ${a}|${pas}|s|flotte`)
      logo(f, x + (fond === DOUX ? 0.32 : 0.29), y + 0.11, 0.38, `Logo ${a}|${pas}|s|flotte`)
      deux(a, b, x + 0.86, y, w - 0.92, ENCRE, gris, `${a}|${pas}|s|flotte`)
    })
  }
  const lien = (x, t, pas) => {
    s.addShape(p.ShapeType.line, { x: x + 0.1, y: 3.15, w: 0.85, h: 0, line: { color: PROFOND, width: 2.25, beginArrowType: 'triangle', endArrowType: 'triangle' }, objectName: `Lien ${t}|${pas}|s|fondu` })
    txt(t, x, 2.76, 1.05, 0.3, { fontSize: 14, fontFace: '+mj-lt', color: PROFOND, align: 'center' }, `Nom du lien ${t}|${pas}|s|fondu`)
  }
  carte(0.7, 3.1, PAPIER, 'Le site', 'Dans le navigateur', 1, 'a', [['react', 'React', 'Interface du dossier'], ['threejs', 'Three.js', 'Avatar 3D (three-vrm)'], ['typescript', 'TypeScript', 'Code vérifié au build']])
  carte(4.85, 3.9, PAPIER, 'Le serveur', 'Sur notre PC, dossiers en mémoire', 2, 'a', [['fastapi', 'FastAPI', 'Documentation API automatique'], ['langgraph', 'LangGraph', 'Parcours prévisible et contrôlé'], ['onnx', 'ONNX Runtime', 'Modèles sans carte graphique']])
  lien(3.8, 'REST', 2)
  carte(9.8, 2.83, DOUX, 'En ligne', 'Voix et texte seulement', 3, 'c', [['groq', 'Groq', 'Écoute et rédaction'], ['mistral', 'Mistral', 'Voix de l’avatar']])
  txt('Secours sur le PC : Piper', 10.05, 4.02, 2.5, 0.6, { fontSize: 14, color: ENCRE, valign: 'middle' }, 'Piper|3|s|flotte')
  lien(8.75, 'HTTPS', 3)
  boite(0.7, 5.2, 11.93, 1.15, PROFOND, {}, 'Panneau développement|4|c|flotte')
  txt('Développement', 1, 5.2, 2.1, 1.15, { fontSize: 18, fontFace: '+mj-lt', color: PAPIER, valign: 'middle' }, 'Développement|4|s|flotte')
  s.addShape(p.ShapeType.line, { x: 6.8, y: 4.84, w: 0, h: 0.32, flipV: true, line: { color: PROFOND, width: 2.25, endArrowType: 'triangle' }, objectName: 'Vers le serveur|4|s|fondu' })
  ;[['colab', 'Google Colab', 'GPU gratuit'], ['pytorch', 'PyTorch', 'Nos deux modèles'], ['huggingface', 'Hugging Face', 'LayoutLMv3 et E5'], ['github', 'GitHub', 'Code et versions']].forEach(([f, a, b], i) => {
    const x = 3.15 + i * 2.38
    logo(f, x, 5.555, 0.44, `Logo ${a}|4|s|flotte`)
    deux(a, b, x + 0.57, 5.475, 1.75, PAPIER, DOUX, `${a}|4|s|flotte`)
  })
}

// 6
page('Sombre', 'Comment ça marche', 'Le modèle reconnaît le type, ou il demande', `[1:48, environ 33 s, 3 clics]
Premier modèle : le type du document. Un réseau EfficientNet regarde l'image, un second modèle lit le texte.
[clic] Le type est accepté seulement si les deux sont d'accord, et assez sûrs. Sinon, l'avatar pose la question.
[clic] Sur 528 images de test, avec des mises en page jamais vues, 308 sont acceptées, sans aucun type faux.
[clic] Pour les 220 autres, il demande au lieu de deviner.`)
fil([0], true)
{
  const X = 7.75
  const v = (i, a, b) => { boite(X + i * 2.52, 1.75, 2.36, 1.35, PROFOND, {}, `Modèle ${i + 1}|1|a|flotte`); txt(a, X + i * 2.52 + 0.2, 1.9, 2, 0.45, { fontSize: 22, color: PAPIER, fontFace: '+mj-lt' }, `${a}|1|a|flotte`); txt(b, X + i * 2.52 + 0.2, 2.4, 2, 0.4, { fontSize: 16, color: DOUX }, `${b}|1|a|flotte`) }
  v(0, 'L’image', 'EfficientNet-B0'); v(1, 'Le texte', 'TF-IDF')
  fleche(X + 1.18, 3.18, 0, 0.5, DOUX, 'Flèche image|2|c|fondu'); fleche(X + 3.7, 3.18, 0, 0.5, DOUX, 'Flèche texte|2|c|fondu')
  s.addText('D’accord : type accepté', { shape: p.ShapeType.roundRect, x: X, y: 3.8, w: 4.88, h: 1.1, rectRadius: 0.12, fill: { color: JAUNE }, color: ENCRE, fontSize: 20, fontFace: '+mj-lt', align: 'center', valign: 'middle', objectName: 'Accepté|2|c|flotte' })
  s.addText('Sinon : l’avatar pose la question', { shape: p.ShapeType.roundRect, x: X, y: 5.2, w: 4.88, h: 1.1, rectRadius: 0.12, fill: { color: NUIT }, line: { color: DOUX, width: 2 }, color: PAPIER, fontSize: 20, align: 'center', valign: 'middle', objectName: 'En doute|2|c|flotte' })
  const w = 6.4, h = w * 832 / 1716
  s.addImage({ path: img('points-acceptes.png'), x: 0.7, y: 1.75, w, h, objectName: 'Images acceptées|3|c|haut', altText: '308 points jaunes : les images acceptées' })
  s.addImage({ path: img('points-doute.png'), x: 0.7, y: 1.75, w, h, objectName: 'Images en doute|4|c|haut', altText: '220 cercles vides : les images en doute' })
  txt([{ text: '308 acceptées (58 %)', options: { color: JAUNE, fontFace: '+mj-lt' } }, { text: ', aucun type faux' }], 0.7, 5.02, w, 0.42, { fontSize: 22, color: PAPIER }, 'Résultat accepté|3|c|fondu')
  txt('220 en doute : l’avatar demande', 0.7, 5.5, w, 0.4, { fontSize: 18, color: DOUX }, 'Résultat en doute|4|c|fondu')
  txt('528 images de test, mises en page jamais vues', 0.7, 5.98, w, 0.32, { fontSize: 14, color: DOUX }, 'Jeu de test|3|c|fondu')
}

// 7
page('Clair', 'Comment ça marche', 'LayoutLMv3 trouve les champs et leur place', `[2:21, environ 25 s, 2 clics]
Deuxième modèle : LayoutLMv3. Il relie chaque mot à un champ : le nom, la date, le numéro.
[clic] Il garde aussi la position du champ. C'est grâce à elle que l'avatar pointe au bon endroit.
[clic] Sur 200 documents jamais vus, le score F1 passe de 0,47 avec des règles simples à 0,95.`)
fil([0], false)
{
  const x = 0.7, y = 1.75, w = 5.9, h = w * 800 / 1240
  s.addImage({ path: img('carte.jpg'), x, y, w, h, objectName: '!!carte', altText: 'Carte d’identité fictive avec les champs trouvés encadrés' })
  const B = { Nom: [0.0565, 0.325, 0.2185, 0.3625], 'Prénom': [0.0565, 0.4562, 0.1556, 0.4938], Naissance: [0.0565, 0.5875, 0.2242, 0.625], 'Numéro': [0.0565, 0.7188, 0.2129, 0.7562], 'Validité': [0.0565, 0.85, 0.2242, 0.8875] }
  Object.entries(B).forEach(([n, b], i) => {
    const q = 0.012, bx = x + (b[0] - q) * w, by = y + (b[1] - q) * h, bw = (b[2] - b[0] + 2 * q) * w, bh = (b[3] - b[1] + 2 * q) * h
    s.addShape(p.ShapeType.rect, { x: bx, y: by, w: bw, h: bh, fill: { color: JAUNE, transparency: 65 }, line: { color: PROFOND, width: 1.75 }, objectName: `Cadre ${n}|1|${i ? 's' : 'a'}|balayage` })
    s.addText(n, { shape: p.ShapeType.roundRect, rectRadius: 0.05, x: x + 1.72, y: by - 0.03, w: 1.2, h: 0.3, margin: 0, fill: { color: PROFOND }, color: PAPIER, fontSize: 14, align: 'center', valign: 'middle', objectName: `Étiquette ${n}|1|s|fondu` })
  })
  txt('L’avatar sait donc où pointer', x, 5.75, w, 0.7, { fontSize: 18, fontFace: '+mj-lt', color: PROFOND }, 'Position|2|c|flotte')
  boite(7, 1.75, 5.63, 4.6, PAPIER, {}, 'Panneau score|3|c|fondu')
  s.addChart(p.charts.BAR, [{ name: 'F1 x 100', labels: ['Règles simples', 'LayoutLMv3'], values: [47.1, 95.1] }], {
    x: 7.2, y: 2.5, w: 5.23, h: 3.1, barDir: 'col', barGapWidthPct: 55, chartColors: ['8FB3B5', 'FFD233'], showLegend: false, showTitle: false,
    showValue: true, dataLabelPosition: 'outEnd', dataLabelFormatCode: '"0,"00', dataLabelFontSize: 28, dataLabelFontFace: '+mj-lt', dataLabelColor: ENCRE,
    catAxisLabelFontSize: 16, catAxisLabelFontFace: '+mn-lt', catAxisLabelColor: ENCRE, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 125, valGridLine: { style: 'none' }, catGridLine: { style: 'none' },
    objectName: 'Score F1|3|c|haut', altText: 'Score F1 : 0,47 avec des règles simples, 0,95 avec LayoutLMv3',
  })
  txt('Score F1 (1 = parfait)', 7.3, 1.95, 5, 0.4, { fontSize: 20, fontFace: '+mj-lt' }, 'Titre du score|3|s|fondu')
  txt('200 documents de test, mises en page et noms jamais vus', 7.3, 5.8, 5.1, 0.35, { fontSize: 14, color: GRIS }, 'Jeu de test|3|s|fondu')
}

// 8
page('Clair', 'Comment ça marche', 'Le LLM dialogue, les règles décident', `[2:46, environ 28 s, 2 clics]
C'est notre choix principal. Le LLM comprend la question et rédige la réponse, mais il ne décide jamais.
[clic] Un moteur de règles fixes contrôle chaque point et donne le verdict : complet, incomplet ou à vérifier. On peut donc toujours l'expliquer.
[clic] Même quand tout est complet, une personne relit et valide. Sans cela, le serveur bloque l'export.`)
fil([1, 2], false)
boite(0.7, 1.75, 4.1, 2.95, PROFOND, {}, 'Panneau LLM')
txt('Le LLM', 1, 1.95, 3.5, 0.5, { fontSize: 26, color: PAPIER, fontFace: '+mj-lt' }, 'Le LLM')
txt('gpt-oss-120b, chez Groq', 1, 2.4, 3.6, 0.32, { fontSize: 14, color: DOUX }, 'Modèle de langue')
txt('Il comprend la question', 1, 2.88, 3.6, 0.4, { color: PAPIER }, 'Rôle 1|1|a|flotte')
txt('Il rédige la réponse', 1, 3.33, 3.6, 0.4, { color: PAPIER }, 'Rôle 2|1|a|flotte')
txt('Il ne décide jamais', 1, 3.95, 3.6, 0.45, { fontSize: 22, color: JAUNE, fontFace: '+mj-lt' }, 'Limite|1|a|flotte')
boite(5.1, 1.75, 7.53, 2.95, PAPIER, {}, 'Panneau règles')
txt('Les règles', 5.4, 1.95, 3.5, 0.5, { fontSize: 26, fontFace: '+mj-lt' }, 'Les règles')
;[['✕', 'La carte est valable', ROUGE], ['✓', 'Le formulaire est signé', VERT], ['✕', 'Le timbre est présent', ROUGE]].forEach(([m, t, c], i) => {
  s.addText(m, { shape: p.ShapeType.ellipse, x: 5.4, y: 2.67 + i * 0.6, w: 0.4, h: 0.4, margin: 0, fill: { color: c }, color: PAPIER, fontSize: 16, fontFace: 'Segoe UI Symbol', align: 'center', valign: 'middle', objectName: `Marque ${i + 1}|2|${i ? 's' : 'c'}|zoom` })
  txt(t, 5.98, 2.67 + i * 0.6, 3.4, 0.4, { valign: 'middle' }, `Contrôle ${i + 1}|2|s|fondu`)
})
;[['Complet', MENTHE, GRIS], ['Incomplet', ROUGE, PAPIER], ['À vérifier', MENTHE, GRIS]].forEach(([t, f, c], i) => s.addText(t, { shape: p.ShapeType.roundRect, rectRadius: 0.1, x: 9.85, y: 2.62 + i * 0.6, w: 2.45, h: 0.5, margin: 0, fill: { color: f }, color: c, fontSize: 18, fontFace: i === 1 ? '+mj-lt' : '+mn-lt', align: 'center', valign: 'middle', objectName: `Verdict ${t}|3|${i ? 'e' : 's'}|fondu` }))
;[['Dossier complet', 0.7, 3.2, PAPIER, ENCRE], ['Une personne relit et valide', 4.65, 4.05, JAUNE, ENCRE], ['Export en PDF', 9.43, 3.2, PAPIER, ENCRE]].forEach(([t, x, w, f, c], i) => {
  s.addText(t, { shape: p.ShapeType.roundRect, rectRadius: 0.12, x, y: 5.05, w, h: 0.75, margin: 0, fill: { color: f }, color: c, fontSize: 20, fontFace: '+mj-lt', align: 'center', valign: 'middle', objectName: `${t}|4|${i ? 's' : 'c'}|balayage` })
  if (i < 2) fleche(x + w + 0.08, 5.425, 0.58, 0, PROFOND, `Flèche ${i + 1}|4|s|balayage`)
})
txt('Sans validation, le serveur bloque l’export', 0.7, 5.98, 11.93, 0.4, { color: ROUGE, fontFace: '+mj-lt', align: 'center' }, 'Blocage|4|s|fondu')

// 9
page('Clair', 'Comment ça marche', 'Il répond avec les fiches, et cite sa source', `[3:14, environ 22 s, 2 clics]
On peut aussi poser une question libre.
[clic] L'application cherche dans les fiches officielles, puis le LLM rédige avec ces passages seulement, et cite la source.
[clic] Le bon passage est trouvé pour 48 questions sur 48, et 58 réponses sur 64 sont justes.`)
fil([1], false)
s.addText('Combien coûte le passeport ?', { shape: p.ShapeType.roundRect, rectRadius: 0.2, x: 3, y: 1.75, w: 4.4, h: 0.75, margin: 0, fill: { color: JAUNE }, color: ENCRE, fontSize: 20, fontFace: '+mj-lt', align: 'center', valign: 'middle', objectName: 'Question|1|a|flotte' })
boite(0.7, 2.85, 5.1, 1.1, MENTHE, { line: { color: PROFOND, width: 1.75, dashType: 'dash' } }, 'Fiche|2|c|balayage')
txt([{ text: 'Fiche « Passeport : Coût et timbre »', options: { fontFace: '+mj-lt', breakLine: true } }, { text: 'Recherche par le sens (E5), en local', options: { fontSize: 14, color: GRIS } }], 0.95, 2.85, 4.7, 1.1, { valign: 'middle' }, 'Texte de la fiche|2|s|balayage')
boite(0.7, 4.3, 6.7, 2.05, PROFOND, {}, 'Réponse|3|e|flotte')
txt('Les droits de timbre sont de cinq cents dirhams, payés avec un timbre électronique.', 1, 4.5, 6.1, 0.85, { fontSize: 20, color: PAPIER, fontFace: '+mj-lt' }, 'Texte de la réponse|3|s|flotte')
txt('Source : portail national Idarati, ministère de l’Intérieur', 1, 5.65, 6.1, 0.4, { fontSize: 16, color: JAUNE }, 'Source|3|s|flotte')
;[['48 / 48', 'Le bon passage est parmi les cinq premiers', 1.75], ['58 / 64', 'La réponse complète est juste', 4.15]].forEach(([n, t, y], i) => {
  boite(7.9, y, 4.73, 2.2, PAPIER, {}, `Panneau ${n}|4|${i ? 's' : 'c'}|flotte`)
  txt(n, 8.2, y + 0.22, 4.1, 0.95, { fontSize: 54, fontFace: '+mj-lt', color: PROFOND }, `${n}|4|s|flotte`)
  txt(t, 8.2, y + 1.25, 4.15, 0.7, { color: ENCRE }, `Légende ${n}|4|s|flotte`)
})

p.addSection({ title: 'Bilan' })
// 10
page('Clair', 'Bilan', 'Ce qui marche, et ce qu’il reste à prouver', `[3:36, environ 19 s, 1 clic]
Aujourd'hui, trois démarches fonctionnent, on parle à l'avatar sans cliquer, et 440 tests automatiques passent.
[clic] Mais nos images sont fabriquées : il reste à tester de vraies photos, à réduire les questions, et à faire essayer l'avatar par d'autres personnes.`)
txt('C’est fait', 0.7, 1.75, 5.5, 0.5, { fontSize: 26, fontFace: '+mj-lt' }, 'C’est fait')
;[['ancien_passeport.jpg', 800], ['cnie.jpg', 800], ['permis.jpg', 800]].forEach(([f, h], i) => s.addImage({ path: img(f), x: 0.7 + i * 1.95, y: 2.45, w: 1.8, h: 1.8 * h / 1240, objectName: `Document ${i + 1}|1|${i ? 'e' : 'a'}|flotte`, altText: 'Document fictif : ' + f.replace('.jpg', '').replace('_', ' ') }))
;['Trois démarches : passeport, carte, permis', 'Une conversation à la voix, sans cliquer', '440 tests automatiques réussis'].forEach((t, i) => {
  s.addText('✓', { shape: p.ShapeType.ellipse, x: 0.7, y: 4.1 + i * 0.68, w: 0.42, h: 0.42, margin: 0, fill: { color: VERT }, color: PAPIER, fontSize: 16, fontFace: 'Segoe UI Symbol', align: 'center', valign: 'middle', objectName: `Fait ${i + 1}|2|${i ? 's' : 'a'}|zoom` })
  txt(t, 1.3, 4.1 + i * 0.68, 5.2, 0.42, { valign: 'middle' }, `Texte fait ${i + 1}|2|s|fondu`)
})
boite(6.95, 1.75, 5.68, 4.6, PROFOND, {}, 'Panneau reste|3|c|flotte')
txt('Il reste à faire', 7.3, 1.98, 5, 0.5, { fontSize: 26, fontFace: '+mj-lt', color: PAPIER }, 'Il reste à faire|3|s|flotte')
;[['Tester de vraies photos', 'Nos images sont fabriquées'], ['Poser moins de questions', '42 % des images demandent une confirmation'], ['Faire essayer l’avatar', 'Par des personnes hors du projet']].forEach(([a, b], i) => {
  txt(a, 7.3, 2.8 + i * 1.12, 5, 0.42, { fontSize: 20, fontFace: '+mj-lt', color: JAUNE }, `Suite ${i + 1}|3|s|flotte`)
  txt(b, 7.3, 3.22 + i * 1.12, 5.1, 0.4, { fontSize: 16, color: PAPIER }, `Détail suite ${i + 1}|3|s|flotte`)
})

// 11
page('Couverture', 'Bilan', 'Merci de votre attention', `[3:55, environ 5 s]
Merci de votre attention. Nous sommes prêts pour vos questions.

QUESTIONS PROBABLES
- Pourquoi 58 % seulement ? C'est un choix : accepter seulement les cas sûrs. Zéro erreur observée ne prouve pas zéro erreur possible.
- Pourquoi l'image et le texte ensemble ? Le texte seul est meilleur que l'image seule. Exiger l'accord des deux évite les types faux.
- Pourquoi LayoutLMv3 ? Il donne la position de chaque champ, et l'avatar en a besoin pour pointer.
- Le F1 de 0,95 vient d'où ? 200 documents de test, avec des mises en page et des noms jamais vus. Le fichier réduit utilisé par l'application obtient 0,946.
- Qui décide si le dossier est complet ? Des règles fixes, jamais le LLM. Puis une personne valide.
- Que part-il en ligne ? La voix et les questions masquées chez Groq, la phrase à dire chez Mistral. Jamais un document.
- Qu'est-ce que LangGraph fait ? Il enchaîne les étapes et attend la validation humaine avant l'export.
- Est-ce que l'agent choisit ses outils ? Le LLM comprend la demande, puis le graphe choisit l'outil parmi ceux permis à cette étape. C'est voulu : un dossier administratif demande un parcours prévisible et vérifiable.
- Pourquoi pas de base de données ni de ChromaDB ? Les dossiers restent en mémoire et s'effacent après une heure : aucun document sur le disque. Et 44 passages se comparent directement en mémoire.
- Pourquoi Groq et Mistral ? Groq est gratuit pour notre usage, et Mistral donne une bonne voix française. Si Mistral tombe, Piper parle sur le PC.
- Et la caméra ? On dépose une photo du document. Il n'y a pas de caméra en direct.`)
s.addImage({ path: img('enset.png'), x: 0.7, y: 0.55, w: 1.55, h: 0.631, objectName: 'Logo ENSET', altText: 'Logo de l’ENSET Mohammedia' })
txt('Nous attendons vos questions', 0.7, 3.75, 6.5, 0.5, { fontSize: 24, color: DOUX }, 'Questions|1|a|flotte')
txt([{ text: 'Marouane Mounir, Abdelali Saadli', options: { breakLine: true } }, { text: 'Muhammad Irfan Wahyudi, Abdellah Khaiy' }], 0.7, 5.3, 6.5, 0.8, { fontSize: 18, color: PAPIER, fontFace: '+mj-lt' }, 'Membres|2|a|flotte')
s.addImage({ path: img('arche.png'), x: 8.02, y: 1.02, w: 4.585, h: 6.48, objectName: '!!arche', altText: 'L’avatar 3D dans une arche' })

const sortie = process.argv[2]
p.writeFile({ fileName: sortie }).then(() => applyTheme(sortie, THEME)).then(() => console.log('ok'))
