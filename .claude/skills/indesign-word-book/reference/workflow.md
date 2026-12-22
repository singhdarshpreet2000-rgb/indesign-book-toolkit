# Word -> new InDesign book: decisions, process and lessons (all books)

## Decide with the user first (GATE 1) - these change everything
1. **Style source**: which finished InDesign file the new book must look like (only read, never changed).
2. **Trim / margins**: normally the style source's (`page.*`), not the Word page size.
3. **Structure**: unit page + blank verso + opener on a recto? Banner word (`bannerWord`)? Even page count per unit?
4. **Running heads and folios**: what goes left/right, folio in the header or at the foot.
5. **Look**: unit-page colours, table header/banding, caption label ("Fig." or "Figure"), reference style, wide-table handling.

## Starting a new book
1. `wordbook.py init <job> <docx> <style.indd>`; set `book`, `replaceHeaderText`.
2. Set the Word patterns in the **job config** if `units` finds nothing: `patterns.unitBannerTable` / `unitContents` / `unitHeading` /
   `tocTitle` / `titles`, `equation`; `text.grepStyles`; `text.chemFormulas` for science books.
3. Create a book folder `.claude/skills/<book>-book/` (SKILL.md, memory.md, reference/house-rules.md from
   `house-rules-template.md`). Book decisions go there; general lessons go to the generic files.
4. Build ONE unit, review it, get it approved, then batch the rest.

## When the editor returns a corrected file
1. Copy it to `work/<job>/editor/`; never work on the original.
2. Dump editor and our file read-only with `scripts/dump_book.jsx <file.indd> <outPrefix>` and diff paragraphs, styles, tables,
   figures and page fill (match paragraphs by text, not by index, so moves show up).
3. Write a gap table (where / ours / editor / rule to learn), add each rule to the book's house rules, implement it as a **config
   option** with a generic default, test on one unit, then rebuild.

## Process lessons
- Test a new script feature on ONE unit before a batch (one bug once failed all 12 builds).
- After every rule change re-check units already approved: new rules regress old ones (reference sorting, section detection).
- Order inside the build matters: place landscape/extra pages BEFORE page-fill optimisation.
- Verify word for word after every build; moved figures/tables are compared as sets, text order otherwise unchanged.
- Compare unit contents before building: an author may paste the same text under two unit banners.
- A "missing" header or "empty" cell may be hidden overset text, not an author omission: check before raising a query.
- Before rebuilding over an approved file, copy it to `outDir/vN_<label>/`.

## Layout behaviour that editors preferred (generic defaults)
- Figure right after the paragraph that first mentions it; not above its introducing paragraph.
- Never shrink a figure below ~85 % of the column to fill a page; move text up past it, float it to the next page top, squeeze a
  following table's first rows, or set space-after to 0 on a few paragraphs.
- Keep image pixels: crop only white margins; export PDF without downsampling and with lossless compression.

## Word input traps
- Heading styles are unreliable (captions or review labels tagged as headings): test caption patterns first; Heading 1 ends a section.
- Automatic list numbering is not in the text: rebuild it from `numbering.xml`; verification must include it.
- Leftover cover text can sit between units (after a run of empty paragraphs): leave it out and raise a query.
- Table captions may follow their table; PNGs may have no resolution; the body font may lack ₂ ⁺ ⁻ ∝ (convert / fallback font).

## Learning a new book from an editor's FIRST chapter (Textbook on Aquaculture, 2026-11-28)
- Copy the editor's .indd to `work/<job>/editor/`, then: `dump_book.jsx` (styles, paragraphs, pages), an IDML export of the
  COPY (parse `Stories/*.xml` for character runs: bold run-ins, italics, bullet fonts), page JPEGs described by an agent.
- Find the editor's chapter in Word (match its last paragraph), then diff the FULL story text (from the IDML, not the
  truncated dump) word for word: every difference is either a typesetting rule (numbers typed in, curly quotes) or an
  editorial text change (e.g. heading + paragraph merged with a colon) that needs the user's approval as a rule.
- Check `doc.fonts` status in the sample: a font that is substituted / not available here renders as a different face
  in our exports and page images (Bodoni MT, Cambria). Get the font files before building openers.
- Compiled manuscripts: map the CONTENTS list against the body before anything else. Look for whole Parts pasted twice
  (compare word overlap per chapter), chapters only in the CONTENTS, and body sections missing from the CONTENTS.
- Audit images up front: screen-sized PNG/JPEGs (1920x1080 ...) are screenshots of other publications; images under
  ~600 px wide are too small for print. Both are author queries; list them before the first build.
