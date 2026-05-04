# Design — Module Markdown style Obsidian

**Date :** 2026-04-19
**Branche :** feature/notes-module
**Statut :** Approuvé, prêt pour implémentation

---

## Contexte

Le module Notes de QuizManager permet de visualiser les fichiers `.md` générés par le pipeline PDF→Claude dans `03_COURS/`. Il existe déjà un rendu de base (`ui/md_renderer.py`) avec wiki-links cliquables et une modale d'édition de notes personnelles.

L'objectif est de rendre ce module comparable à Obsidian : rendu riche, édition inline fluide (Live Preview), et navigation structurée dans de longs documents de cours (74 slides pour certains fichiers).

---

## Axes retenus

| Axe | Décision |
|---|---|
| Mode édition | **Live Preview** — clic sur un bloc → édition markdown inline, re-render au blur |
| Callouts | **Auto-mapping à la lecture** — les patterns maison (`> **Definition:**` etc.) sont affichés comme callouts sans modifier les fichiers |
| Rendu | Callouts colorés, tableaux, code highlighting, images inline, wikilinks + hover preview, slides visuellement distincts |
| Navigation | TOC flottante avec suivi de scroll, raccourcis clavier, breadcrumb, Ctrl+F |

---

## Architecture

### Vue d'ensemble

```
Fichier .md
    │
    ▼
BlockParser          (core/md_block_parser.py — nouveau)
    │  → [SlideBlock, CalloutBlock, TableBlock, CodeBlock, ImageBlock, ParagraphBlock]
    ▼
NoteRenderer         (ui/md_renderer.py — refonte)
    │  → instancie un widget CTkFrame par bloc
    ├── SlideWidget
    ├── CalloutWidget
    ├── TableWidget
    ├── CodeWidget
    ├── ImageWidget
    └── ParagraphWidget
    ▼
NoteView             (ui/notes_view.py — extension)
    → TOC sidebar, breadcrumb, Ctrl+F, raccourcis clavier, Live Preview orchestration
```

### Live Preview

Chaque widget expose deux méthodes :
- `enter_edit_mode()` : remplace le rendu par un `CTkTextbox` pré-rempli du markdown source du bloc
- `exit_edit_mode()` : re-parse le markdown modifié → recrée uniquement ce widget → sauvegarde le fichier

Seul le bloc cliqué est en édition à un moment donné. `NoteView` s'assure qu'un `exit_edit_mode()` est déclenché avant tout changement de bloc actif.

---

## Composants

### Nouveaux fichiers

#### `core/md_block_parser.py`

Dataclasses de blocs :
```python
@dataclass
class SlideBlock:
    number: int
    title: str
    raw_markdown: str   # markdown complet du bloc pour re-édition

@dataclass
class CalloutBlock:
    callout_type: str   # "note", "tip", "warning", "definition", etc.
    title: str          # optionnel
    body: str
    raw_markdown: str
    source: str         # "native" | "automap"  (pour savoir si [!note] ou > **Definition:**)

@dataclass
class TableBlock:
    headers: list[str]
    rows: list[list[str]]
    raw_markdown: str

@dataclass
class CodeBlock:
    language: str
    code: str
    raw_markdown: str

@dataclass
class ImageBlock:
    path: str           # chemin relatif ou nom de fichier
    alt: str
    raw_markdown: str

@dataclass
class ParagraphBlock:
    content: str        # markdown inline (bold, italic, wikilinks, code spans)
    raw_markdown: str
```

Auto-mapping callouts (détection par regex, priorité sur syntaxe native) :

| Pattern détecté | Type callout |
|---|---|
| `> **Definition:** ...` | `definition` |
| `> **[Note - ...]:** ...` | `note` |
| `> **[+]:** ...` | `tip` |
| `> [!note]` | `note` (natif) |
| `> [!warning]` / `[!caution]` | `warning` (natif) |
| `> [!tip]` / `[!hint]` | `tip` (natif) |
| `> [!important]` | `important` (natif) |

#### `ui/note_widgets.py`

Six classes héritant de `CTkFrame` :

- **`SlideWidget`** : badge numéroté + titre coloré + barre séparatrice + corps (appelle récursivement NoteRenderer sur le contenu du slide)
- **`CalloutWidget`** : bord coloré gauche + icône + titre + corps, couleur selon type
- **`TableWidget`** : grille de `CTkLabel` dans un `CTkFrame` avec alternance de fond
- **`CodeWidget`** : `CTkTextbox` monospace read-only + regex highlighting par langage (bash, python, sql, générique)
- **`ImageWidget`** : `CTkLabel` avec `CTkImage` chargée via PIL ; fallback placeholder si image non trouvée
- **`ParagraphWidget`** : `CTkLabel` avec parsing inline (bold, italic, `code`, wikilinks cliquables + hover preview)

Chaque classe expose :
```python
def enter_edit_mode(self) -> None: ...
def exit_edit_mode(self) -> str: ...   # retourne le markdown modifié
def highlight(self, ranges: list[tuple[int,int]]) -> None: ...  # pour Ctrl+F
```

#### `ui/note_search.py`

Barre de recherche Ctrl+F :
- Overlay en haut du NoteView (s'insère sans reflow)
- Champ texte + compteur "3 / 7" + boutons ↑↓ + fermeture Échap
- Appelle `widget.highlight(ranges)` sur tous les widgets avec occurrences
- Navigation scroll vers l'occurrence courante

### Fichiers modifiés

#### `ui/md_renderer.py`

Devient un **dispatcher léger** :
```python
def render(blocks: list[Block], container: CTkScrollableFrame, on_edit_start: Callable) -> list[BaseWidget]:
    widgets = []
    for block in blocks:
        widget = WIDGET_MAP[type(block)](container, block, on_edit_start)
        widget.pack(fill="x", padx=8, pady=2)
        widgets.append(widget)
    return widgets
```

#### `ui/notes_view.py`

Ajouts :
1. **Breadcrumb bar** : `CTkFrame` horizontal en haut, labels cliquables `Cours › Fichier › Slide N › Sous-section`
2. **TOC sidebar** : liste scrollable des `SlideBlock`, surlignage du slide actuellement visible (détection par position Y des widgets vs viewport)
3. **Raccourcis clavier** :
   - `↑` / `↓` : scroll vers slide précédent / suivant
   - `Ctrl+G` : dialogue "Aller au slide N"
   - `Alt+←` : historique de navigation (pile des positions visitées)
   - `Ctrl+F` : ouvre `NoteSearch`
   - `Ctrl+S` : `exit_edit_mode()` sur le widget actif
4. **Orchestration Live Preview** : registre du widget actif, `exit_edit_mode()` avant tout changement

#### `requirements.txt`

```
Pillow>=10.0.0   # images inline ![[img.png]]
```

---

## Wikilinks

Syntaxe supportée :
- `[[Note]]` → navigation vers `Note.md` dans `03_COURS/`
- `[[Note#Heading]]` → navigation + scroll vers le heading
- `[[Note|Alias]]` → affiche "Alias", pointe vers `Note.md`
- `[[Note#Heading|Alias]]` → combiné

Apparence :
- **Résolu** (fichier trouvé) : texte bleu souligné pointillé, hover preview (popup `CTkToplevel` avec les 3 premières lignes du bloc cible)
- **Non résolu** (fichier introuvable) : texte grisé souligné pointillé, hover affiche "Note non trouvée"

Hover preview : `CTkToplevel` sans barre de titre, positionné sous le lien, disparaît au `<Leave>`.

---

## Rendu visuel — Palette de couleurs

Basé sur le thème dark existant (`ui/theme.py`) :

| Élément | Couleur bordure | Fond |
|---|---|---|
| Callout `note` / `[Note - date]` | `#4a9eff` | `#1a2a3a` |
| Callout `tip` / `[+]` | `#3dba6f` | `#1a2a1a` |
| Callout `warning` | `#f0b429` | `#2a2010` |
| Callout `definition` | `#9b59b6` | `#1e1a2a` |
| Callout `important` | `#e05d5d` | `#2a1a1a` |
| Slide header | `#1e3a5f` | badge `#7cb8e8` |
| Table header | `#1e3a5f` | texte `#7cb8e8` |
| Code block | `#2a2a4a` | fond `#1a1a2e` |

---

## Flux de données

```
1. Ouverture note
   NoteView.load_file(path)
     → BlockParser.parse(text) → [Block...]
     → NoteRenderer.render(blocks) → [Widget...]
     → TOC ← SlideBlocks
     → Breadcrumb ← Slide 1

2. Scroll
   NoteView détecte widget central visible
     → TOC.set_active(slide_index)
     → Breadcrumb.update(slide_title)

3. Clic sur bloc
   Widget.on_click() → enter_edit_mode()
   NoteView.set_active_widget(widget)  # exit sur l'ancien si nécessaire

4. Fin d'édition
   Widget.exit_edit_mode()
     → BlockParser.parse_single(nouveau_texte) → nouveau_bloc
     → NoteRenderer.replace_widget(widget, nouveau_bloc)
     → FileManager.patch_file(path, old_raw, new_raw)

5. Ctrl+F
   NoteSearch.open()
     → pour chaque widget → widget.highlight(occurrences)
     → scroll vers occurrence courante
```

---

## Vérification / Tests

1. **Rendu** : ouvrir `01.1_Informatique_vue-densemble_V26.4.md` → vérifier que chaque type de bloc est correctement rendu (callouts colorés, table CRUD, image embed, code bash, wikilinks)
2. **Auto-mapping** : vérifier que `> **Definition:**`, `> **[Note - ...]:**`, `> **[+]:**` s'affichent comme callouts sans modifier le fichier
3. **Live Preview** : cliquer sur un callout → vérifier passage en mode source → modifier → blur → vérifier re-render + sauvegarde fichier
4. **Wikilinks** : cliquer `[[Vocabulaire#Firmware]]` → vérifier navigation + scroll vers le bon heading dans `Vocabulaire.md`
5. **TOC** : scroller dans un long fichier → vérifier que le slide courant est surligné dans la sidebar
6. **Ctrl+F** : rechercher "kernel" → vérifier surlignage dans plusieurs blocs + compteur + navigation ↑↓
7. **Raccourcis** : `↑`/`↓` entre slides, `Alt+←` retour historique
8. **Images** : vérifier rendu de `![[architecture_securite_niveaux.png]]` + placeholder si fichier absent
