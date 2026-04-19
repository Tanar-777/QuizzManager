# Design — Gestion des prompts LLM

**Date :** 2026-04-19  
**Statut :** Approuvé

---

## Contexte

QuizManager utilise un LLM pour plusieurs tâches de génération (synthèse de slides, génération de questions, future review d'examens). Les prompts associés sont actuellement soit hardcodés dans le code Python (`MdSynthesizer`), soit stockés comme fichiers `.md` manuels non intégrés à l'UI (`Question_generators_prompt/`).

L'objectif est de centraliser tous les prompts LLM dans un dossier dédié et d'offrir une interface d'édition directement dans l'application, extensible à tout nouveau cas d'usage LLM futur.

---

## Objectif

Ajouter un onglet **Prompts** dans la `LLMSettingsModal` existante permettant de :
- Sélectionner un prompt parmi ceux disponibles
- Le visualiser et l'éditer (via le widget markdown réutilisable, branché en relecture)
- Le sauvegarder ou le rétablir à sa valeur par défaut

---

## Architecture

### 1. Dossier `prompts/`

```
prompts/
├── defaults/                  ← copies originales immuables (git-tracked)
│   ├── synthesis.md
│   └── question_generator.md
├── synthesis.md               ← prompt actif, éditable par l'utilisateur
└── question_generator.md      ← prompt actif, éditable par l'utilisateur
```

- `prompts/` est à la racine du projet
- `prompts/defaults/` contient les versions originales non modifiables, utilisées pour "Rétablir défaut"
- Les fichiers actifs dans `prompts/` sont git-tracked mais peuvent diverger selon l'utilisateur

### 2. Registre des prompts

Un dictionnaire Python dans `core/prompt_manager.py` mappe les libellés UI aux fichiers :

```python
PROMPT_REGISTRY: dict[str, str] = {
    "Synthèse slides":         "synthesis.md",
    "Générateur de questions": "question_generator.md",
}
```

Ajouter un nouveau prompt = ajouter une entrée au registre + créer les fichiers dans `prompts/` et `prompts/defaults/`.

### 3. `PromptManager` — `core/prompt_manager.py`

Interface simple, pas de logique UI :

```python
class PromptManager:
    def list_prompts(self) -> list[str]
        # Retourne les noms humains du registre (clés de PROMPT_REGISTRY)

    def load(self, name: str) -> str
        # Lit et retourne le contenu du fichier actif prompts/<fichier>

    def save(self, name: str, content: str) -> None
        # Écrit le contenu dans prompts/<fichier>

    def reset_to_default(self, name: str) -> str
        # Copie prompts/defaults/<fichier> → prompts/<fichier>
        # Retourne le contenu par défaut
```

Les modules core (`MdSynthesizer`, futurs générateurs) reçoivent le prompt comme **paramètre string** — ils n'accèdent pas directement au fichier ni à `PromptManager`. `PromptManager` est utilisé uniquement dans la couche UI/AppWindow.

---

## UI — Onglet Prompts dans `LLMSettingsModal`

### Refactoring de la modale

- `LLMSettingsModal` passe de scroll vertical à `CTkTabview` à deux onglets : **Config** (contenu actuel inchangé) et **Prompts**
- Géométrie : `440x600` → `600x680`

### Layout de l'onglet Prompts

```
PROMPTS
────────────────────────────────────────────
[ Synthèse slides              ▼ ]   [📁]

────────────────────────────────────────────
┌──────────────────────────────────────────┐
│                                          │
│   CTkTextbox scrollable (placeholder)   │
│   → remplacé par MarkdownEditorWidget   │
│     lors de la relecture du module MD   │
│                                          │
└──────────────────────────────────────────┘

[ Rétablir défaut ]         [ Sauvegarder ]
────────────────────────────────────────────
```

**Éléments :**

| Élément | Comportement |
|---|---|
| Dropdown | Liste les prompts du registre ; au changement, charge le fichier correspondant dans la zone d'édition |
| Bouton 📁 | Ouvre `prompts/` dans l'explorateur système (`os.startfile` / `subprocess`) |
| Zone d'édition | `CTkTextbox` scrollable pour l'instant, sera remplacé par le widget markdown réutilisable en relecture |
| Rétablir défaut | Appelle `PromptManager.reset_to_default()`, recharge la zone d'édition |
| Sauvegarder | Appelle `PromptManager.save()` avec le contenu courant de la zone d'édition |

---

## Intégration avec les modules core

### MdSynthesizer

Le prompt de synthèse actuellement hardcodé (lignes 77–87 de `core/md_synthesizer.py`) est extrait vers `prompts/synthesis.md`. `MdSynthesizer.synthesize()` reçoit le prompt en paramètre (ou via `PromptManager` injecté).

### Futurs modules

Chaque nouveau module LLM (review d'examens, etc.) :
1. Ajoute son prompt dans `prompts/` et `prompts/defaults/`
2. Ajoute une entrée dans `PROMPT_REGISTRY`
3. Le prompt apparaît automatiquement dans l'UI

---

## Ce qui est hors périmètre

- Versioning des prompts (historique des modifications)
- Prompts par cours (un prompt différent selon le cours sélectionné)
- Import/export de prompts via l'UI (le bouton 📁 suffit pour l'instant)

---

## Points de relecture

- **Widget markdown** : la zone `CTkTextbox` est un placeholder. Lors de la finalisation du module markdown réutilisable, remplacer le `CTkTextbox` par le widget dans `ui/llm_settings_modal.py` uniquement — aucun autre fichier n'est impacté.
- **Injection du prompt dans MdSynthesizer** : vérifier que l'interface d'appel depuis `ImportView` / `AppWindow` passe bien le prompt chargé par `PromptManager`.
