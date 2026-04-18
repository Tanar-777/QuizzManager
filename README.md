# QuizManager

Application desktop pour passer des quiz interactifs générés depuis des dossiers cours structurés.

**Python 3.11+** · **CustomTkinter** · **Windows / macOS / Linux**

---

## Fonctionnalités

- Chargement de dossiers cours (multi-cours supporté)
- Questions **MCQ** avec mélange aléatoire des options
- Questions **ouvertes** avec affichage de la réponse attendue
- Deux modes de correction : **à la fin** (tout d'un coup) ou **immédiate** (carte par carte)
- Filtres : difficulté, type de question, ordre aléatoire ou original
- Score automatique (questions MCQ) + sauvegarde des sessions en JSON
- Mémoire des dossiers connectés entre sessions
- Validation du format des quiz avec log des anomalies dans le terminal
- Scroll fluide avec inertie
- **Lecteur de notes** : affichage des fichiers `.md` générés dans `03_COURS/`, wiki-liens `[[nom]]` cliquables entre fichiers, annotation par slide assistée par IA

---

## Prérequis

- Python **3.11** ou supérieur
- pip

---

## Installation

```bash
git clone https://github.com/<ton-compte>/QuizManager.git
cd QuizManager
pip install -r requirements.txt
```

**Lancer l'app :**

```bash
python main.py
```

Sur Windows, tu peux aussi double-cliquer sur `launch.bat`.

---

## Structure d'un dossier cours

Pour qu'un dossier soit reconnu par l'app, il doit respecter cette structure exacte :

```
mon_cours/
├── .course-config.json              ← REQUIS — identifie le dossier comme un cours
├── 03_COURS/                        ← optionnel — fichiers .md pour le lecteur de notes
│   ├── chapitre_1.md
│   └── chapitre_2.md
└── 04_EXERCICES/
    ├── templates/                   ← REQUIS — contient les fichiers quiz JSON
    │   ├── quiz_chapitre_1.json
    │   └── quiz_chapitre_2.json
    └── Réponses/                    ← créé automatiquement par l'app
        └── 2026-01-15_14-32_quiz_chapitre_1.json
```

### Étape 1 — Créer `.course-config.json`

Ce fichier doit être placé **à la racine** du dossier cours. C'est lui qui permet à l'app de reconnaître le dossier lors du chargement.

Contenu minimal :

```json
{
  "course_name": "Nom affiché dans la sidebar"
}
```

Sans ce fichier, l'app refusera de charger le dossier.

### Étape 2 — Créer le dossier `04_EXERCICES/templates/`

C'est là que doivent être placés tous les fichiers quiz au format JSON.
L'app scanne automatiquement tous les fichiers `.json` présents dans ce dossier.

### Sessions sauvegardées

Après chaque correction, l'app sauvegarde automatiquement la session dans :

```
mon_cours/04_EXERCICES/Réponses/YYYY-MM-DD_HH-MM_<nom_quiz>.json
```

Ce dossier `Réponses/` est créé automatiquement s'il n'existe pas.

---

## Format des quiz JSON

Chaque fichier quiz suit ce schéma :

```json
{
  "meta": {
    "source": "Slides 1-5",
    "generated": "2026-01-15",
    "difficulty": "medium",
    "question_count": 10
  },
  "questions": [ ... ]
}
```

### Structure d'une question MCQ

```json
{
  "id": "q_001",
  "type": "mcq",
  "difficulty": "medium",
  "bloom_level": "Analyze",
  "topic": "Sous-thème affiché sur la carte",
  "question": "Texte complet de la question ?",
  "options": [
    "Bonne réponse  ← TOUJOURS en index 0",
    "Distracteur 1",
    "Distracteur 2",
    "Distracteur 3"
  ],
  "explanation": "Explication affichée après correction.",
  "source_ref": "Slide 3"
}
```

> **Convention critique :** `options[0]` est **toujours** la bonne réponse.
> L'app mélange les options à l'affichage et retrouve la bonne réponse par sa position initiale.

### Structure d'une question ouverte

```json
{
  "id": "q_002",
  "type": "open",
  "difficulty": "hard",
  "bloom_level": "Evaluate",
  "topic": "Sous-thème",
  "question": "Texte de la question ouverte ?",
  "options": [
    "Réponse attendue concise (affichée après correction)"
  ],
  "explanation": "Contexte supplémentaire et points clés.",
  "source_ref": "Slide 7"
}
```

Les questions ouvertes ne sont pas notées automatiquement — la réponse attendue
est affichée après correction pour auto-évaluation.

### Valeurs acceptées

| Champ | Valeurs |
|---|---|
| `type` | `"mcq"` · `"open"` |
| `difficulty` | `"easy"` · `"medium"` · `"hard"` · `"mixed"` · `""` (optionnel) |
| `bloom_level` | libre (Remember, Understand, Apply, Analyze, Evaluate, Create) |

---

## Module Notes (lecteur `.md`)

L'onglet **📝 Notes** permet de lire les fichiers Markdown générés dans `03_COURS/` d'un dossier cours.

### Format attendu des fichiers `.md`

```
# Summary — nomducours
> Source: nomducours.txt | Slides: 12 | Generated: 2026-04-16

## Slide 1 — Titre de la slide
- idée clé 1
- idée clé 2
> **Definition:** terme — définition

## Slide 2 — Autre titre
...
```

### Fonctionnement

- **Arbre des fichiers** : tous les `.md` de `03_COURS/` sont listés dans le panneau gauche
- **Rendu markdown** : headers hiérarchiques, bullets, blockquotes, images (référencées), gras `**...**`
- **Wiki-liens** : `[[autrefichier]]` → souligné bleu, clic pour naviguer vers ce fichier
- **Boutons "+ note"** : un bouton par section Slide — ouvre un modal d'annotation

### Ajouter une note à une slide

1. Cliquer sur "+" à côté d'une section → modal avec aperçu de la slide
2. Saisir la note manuellement, **ou** cliquer "Générer avec IA" pour une note auto-générée
3. "Enregistrer" → la note est insérée dans le fichier `.md` :

```
> 📝 **Note personnelle :** texte de la note
```

Une seule note par section — une deuxième sauvegarde remplace la précédente.

---

## Générer des quiz avec un LLM

Le dossier [`Question_generators_prompt/`](Question_generators_prompt/) contient
des prompts prêts à l'emploi pour générer des fichiers quiz JSON compatibles avec
QuizManager. Copie le contenu du fichier dans ton LLM préféré (Claude, GPT, Gemini…),
remplis les variables entre crochets `[...]`, et place le JSON généré dans
`04_EXERCICES/templates/` de ton dossier cours.

| Fichier | Langue |
|---|---|
| [`generateur de question prompts.md`](Question_generators_prompt/generateur%20de%20question%20prompts.md) | Français |
| [`Questions prompt generator.md`](Question_generators_prompt/Questions%20prompt%20generator.md) | English |

> **Convention critique rappelée dans les prompts :** `options[0]` est toujours
> la bonne réponse. Le programme mélange les options à l'affichage — c'est la
> position initiale qui détermine la correction.

---

## Tests

```bash
pytest
```

29 tests couvrant les modèles, le moteur de quiz, la gestion des fichiers, le lecteur de notes et le renderer markdown.

---

## Architecture

```
main.py                       Point d'entrée, configuration du logger
core/
  models.py                   Dataclasses : Question, ShuffledQuestion, Session
  quiz_engine.py              Shuffle des questions/options, évaluation des réponses
  file_manager.py             Lecture/écriture JSON cours et sessions
  config_manager.py           Persistance de la config app (AppData/Local)
  quiz_validator.py           Validation du format des quiz, logging des erreurs
  md_reader.py                Scan 03_COURS/, parse sections Slide N, append_note()
  md_synthesizer.py           Génération de résumés .md via Claude (stub inclus)
  pdf_extractor.py            Extraction de texte depuis PDF pour l'import
ui/
  app_window.py               Fenêtre principale, orchestration
  sidebar.py                  Navigation quizzes/import/notes, panneau réglages
  settings_panel.py           Contrôles : ordre, mode correction, filtres
  quiz_view.py                Zone de quiz, smooth scroll, bannière d'avertissement
  notes_view.py               Lecteur de notes : arbre fichiers, rendu md, modal note IA
  import_view.py              Import de PDF et génération de résumés .md
  md_renderer.py              Rendu markdown → tags tkinter, wiki-liens cliquables
  theme.py                    Constantes couleurs et polices (design tokens)
  renderers/
    base.py                   Classe abstraite QuestionRenderer
    mcq_renderer.py           Renderer MCQ (radio buttons, correction vert/rouge)
    open_renderer.py          Renderer question ouverte (textbox, réponse attendue)
    unsupported_renderer.py   Renderer fallback pour types non supportés
tests/
  test_models.py
  test_quiz_engine.py
  test_file_manager.py
  test_md_reader.py
  test_md_renderer.py
```

---

## Ajouter un nouveau type de question

Le système de renderers est conçu pour être extensible en 3 étapes :

**1.** Créer `ui/renderers/mon_type_renderer.py` héritant de `QuestionRenderer` :

```python
from ui.renderers.base import QuestionRenderer

class MonTypeRenderer(QuestionRenderer):
    def render(self, parent, sq, **kwargs):
        # Construire et retourner un CTkFrame (la "carte")
        ...

    def get_answer(self):
        # Retourner l'index sélectionné (int) ou None si sans réponse
        ...

    def show_correction(self, correct_index):
        # Appliquer le feedback visuel vert/rouge
        ...
```

**2.** Enregistrer dans `ui/quiz_view.py` :

```python
_RENDERER_MAP = {
    "mcq":      MCQRenderer,
    "open":     OpenRenderer,
    "mon_type": MonTypeRenderer,   # ← ajouter ici
}
```

**3.** Aucune autre modification nécessaire.

---

## Licence

MIT
