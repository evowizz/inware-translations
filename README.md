# Inware Translations

This repository is dedicated to the translation of the [Inware Android app](https://play.google.com/store/apps/details?id=com.evo.inware).

## Repository Structure

The repository is split into folders, one per language. These are named *values-X*, where *X* represents an [ISO 639-1 language code](https://en.wikipedia.org/wiki/List_of_ISO_639-1_codes). For example, *values-de* represents the German language. A region is added when a language differs between countries, for example *values-pt-rBR* for Portuguese (Brazil), or *values-zh-rCN* and *values-zh-rTW* for Simplified and Traditional Chinese. Each folder houses a `strings.xml` file, and *values* holds the English source.

### 2025 Update

As of Inware 7, all strings have been rewritten for clarity and consistency with a new naming system. The old strings are preserved for reference in the `legacy/values-X/strings.xml` files, but must not be edited. Legacy strings are no longer used in Inware.

## Contributing

The *strings.xml* files house the copy displayed in Inware. They comprise an entry for each bit of text. The `string` tags themselves must not be edited, only the text between them. For example, translating a string into Polish:

```diff
- <string name="generic_allow">Allow</string>
+ <string name="generic_allow">Zezwól</string>
```

Every language file lists all of Inware's strings. Strings that are not translated yet are in English: replace the English text with your translation, and leave everything else as it is.

### Placeholders and nested tags

Some strings contain nested tags and/or placeholders. Placeholders (like `%s`, `%d` or `%1$s`) and `xliff:g` tags must not be edited, only the text outside the tags. For example, in Polish:

```diff
- <string name="hardware_cluster_category">Cluster #<xliff:g example="1" id="cluster_number">%d</xliff:g></string>
+ <string name="hardware_cluster_category">Klaster #<xliff:g example="1" id="cluster_number">%d</xliff:g></string>
```

Numbered placeholders, like `%1$s` and `%2$d`, can be moved around when your language needs a different word order, as long as each one is kept.

### Special characters

Some characters need to be written differently in *strings.xml*:

- An apostrophe is written `\'`, for example `L\'application`.
- A double quote is written `\"`.
- An ampersand is written `&amp;`, and a `<` is written `&lt;`.

### Plurals

Some strings change with a number, like "1 core" and "8 cores". They are written as `plurals`, with one `item` for each form:

```xml
<plurals name="hardware_cpu_cores_tile_a11y_summary">
    <item quantity="one"><xliff:g example="1" id="core_count">%1$d</xliff:g> core, highest frequency <xliff:g example="2850 MHz" id="frequency">%2$s</xliff:g></item>
    <item quantity="other"><xliff:g example="8" id="core_count">%1$d</xliff:g> cores, highest frequency <xliff:g example="2850 MHz" id="frequency">%2$s</xliff:g></item>
</plurals>
```

Each language has its own forms, so your translation can have different items than English. Use the quantities your language needs (`zero`, `one`, `two`, `few`, `many` and `other`), as listed in the [Unicode plural rules](https://www.unicode.org/cldr/charts/latest/supplemental/language_plural_rules.html). The `other` item is always required. Keep the number placeholder in every item: in some languages, the `one` form is also used for numbers like 21 or 31.

### Adding a language

If no folder exists for your target language yet, create one following the naming convention described in "[Repository Structure](#repository-structure)", copy [*values*/*strings.xml*](https://github.com/evowizz/inware-translations/blob/main/values/strings.xml) into it and translate its strings. Files must be saved as UTF-8.

### Submitting your translation

You are also welcome to correct existing translations. To do so, find the appropriate `string` tag in the localized *strings.xml* file and edit its content.

To submit a contribution for review, create a pull request. Each pull request is checked automatically for broken tags, duplicate or unknown strings, changed placeholders and plurals, and files not saved as UTF-8. Problems are shown on the exact line in the pull request.

New strings may be added while your pull request is open. When that happens, update your branch by merging *main* into it, for example with the "Update branch" button on the pull request. Please don't copy the new strings into your file by hand, as it causes conflicts.

Thanks for your help!

## License

```
Copyright 2021 Dylan Roussel

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```
