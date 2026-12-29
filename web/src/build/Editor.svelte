<!--
  Editor: a small Python editor (CodeMirror 6) for the exercises.

    <Editor label="Step 1" bind:value={code} {inks} mark={{ line: 2, tone: 'error' }} onrun={run} />

  Names listed in `inks` take the color of the same thing in the picture. Tab indents; Escape and
  then Tab leaves the editor, which the page says beside it.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { EditorState, Prec, StateEffect, StateField } from '@codemirror/state';
  import {
    Decoration,
    EditorView,
    MatchDecorator,
    ViewPlugin,
    drawSelection,
    highlightActiveLine,
    keymap,
    lineNumbers,
    type DecorationSet,
    type ViewUpdate,
  } from '@codemirror/view';
  import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands';
  import {
    HighlightStyle,
    bracketMatching,
    indentOnInput,
    indentUnit,
    syntaxHighlighting,
    syntaxTree,
  } from '@codemirror/language';
  import { python } from '@codemirror/lang-python';
  import { tags } from '@lezer/highlight';
  import type { DataKind } from '@kit/kinds';

  interface Props {
    value: string;
    label: string;
    inks?: Partial<Record<string, DataKind>>;
    /** A line to point at: one with an error, or the one that is running. */
    mark?: { line: number; tone: 'error' | 'now' } | null;
    readonly?: boolean;
    /** Id of the text that says which keys do what. */
    describedby?: string;
    /** Ctrl+Enter or Cmd+Enter. */
    onrun?: () => void;
    onchange?: (value: string) => void;
  }
  let {
    value = $bindable(),
    label,
    inks = {},
    mark = null,
    readonly = false,
    describedby = 'editor-keys',
    onrun,
    onchange,
  }: Props = $props();

  let host: HTMLDivElement;
  let view = $state.raw<EditorView>();

  const setMark = StateEffect.define<Props['mark']>();
  const marked = StateField.define<DecorationSet>({
    create: () => Decoration.none,
    update(set, tr) {
      set = set.map(tr.changes);
      for (const effect of tr.effects) {
        if (!effect.is(setMark)) continue;
        const at = effect.value;
        if (!at || at.line < 1 || at.line > tr.state.doc.lines) set = Decoration.none;
        else {
          const { from } = tr.state.doc.line(at.line);
          set = Decoration.set([Decoration.line({ class: `cm-mark-${at.tone}` }).range(from)]);
        }
      }
      return set;
    },
    provide: (field) => EditorView.decorations.from(field),
  });

  /** Colors the names in `inks`, except inside comments and strings. */
  function inked() {
    const words = Object.keys(inks);
    if (!words.length) return [];
    const matcher = new MatchDecorator({
      regexp: new RegExp(`\\b(?:${words.join('|')})\\b`, 'g'),
      decoration: (m, editor, pos) =>
        /Comment|String/.test(syntaxTree(editor.state).resolveInner(pos, 1).name)
          ? null
          : Decoration.mark({ class: `ink-${inks[m[0]]}` }),
    });
    return ViewPlugin.fromClass(
      class {
        set: DecorationSet;
        constructor(v: EditorView) {
          this.set = matcher.createDeco(v);
        }
        update(u: ViewUpdate) {
          this.set = matcher.updateDeco(u, this.set);
        }
      },
      { decorations: (p) => p.set },
    );
  }

  /** A long line wraps to the right of where it starts, because the margin means something in Python. */
  function hanging(v: EditorView): DecorationSet {
    const lines = [];
    for (const { from, to } of v.visibleRanges)
      for (let at = from; at <= to;) {
        const line = v.state.doc.lineAt(at);
        const wide = line.text.search(/\S|$/) + 2;
        const style = `text-indent: -${wide}ch; padding-left: calc(6px + ${wide}ch)`;
        lines.push(Decoration.line({ attributes: { style } }).range(line.from));
        at = line.to + 1;
      }
    return Decoration.set(lines);
  }
  const wrapped = ViewPlugin.fromClass(
    class {
      set: DecorationSet;
      constructor(v: EditorView) {
        this.set = hanging(v);
      }
      update(u: ViewUpdate) {
        if (u.docChanged || u.viewportChanged) this.set = hanging(u.view);
      }
    },
    { decorations: (p) => p.set },
  );

  const look = HighlightStyle.define([
    { tag: [tags.keyword, tags.definitionKeyword, tags.controlKeyword], class: 'cm-word' },
    { tag: tags.comment, class: 'cm-note' },
  ]);

  onMount(() => {
    view = new EditorView({
      parent: host,
      state: EditorState.create({
        doc: value,
        extensions: [
          lineNumbers(),
          history(),
          drawSelection(),
          indentOnInput(),
          bracketMatching(),
          highlightActiveLine(),
          indentUnit.of('    '),
          EditorState.tabSize.of(4),
          python(),
          syntaxHighlighting(look),
          inked(),
          marked,
          EditorView.lineWrapping,
          wrapped,
          EditorView.contentAttributes.of({
            'aria-label': label,
            'aria-describedby': describedby,
            autocapitalize: 'off',
            autocorrect: 'off',
            spellcheck: 'false',
          }),
          Prec.highest(
            keymap.of([{ key: 'Mod-Enter', run: () => (onrun?.(), true), preventDefault: true }]),
          ),
          keymap.of([...defaultKeymap, ...historyKeymap, indentWithTab]),
          EditorView.updateListener.of((u) => {
            if (!u.docChanged) return;
            value = u.state.doc.toString();
            if (
              u.transactions.some(
                (t) =>
                  t.isUserEvent('input') ||
                  t.isUserEvent('delete') ||
                  t.isUserEvent('undo') ||
                  t.isUserEvent('redo') ||
                  t.isUserEvent('move'),
              )
            )
              onchange?.(value);
          }),
          EditorView.editable.of(!readonly),
        ],
      }),
    });
    return () => view?.destroy();
  });

  // Text that comes from outside: another step, "start over", or the answer.
  $effect(() => {
    const next = value;
    if (view && next !== view.state.doc.toString())
      view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: next } });
  });
  $effect(() => {
    const at = mark;
    view?.dispatch({ effects: setMark.of(at) });
  });

  export function focus() {
    view?.focus();
  }
</script>

<div class="editor" bind:this={host}></div>

<style>
  .editor :global(.cm-editor) {
    background: transparent;
    color: var(--text);
    font-size: var(--fs-1);
  }
  .editor :global(.cm-editor.cm-focused) {
    outline: var(--focus);
    outline-offset: -2px;
  }
  .editor :global(.cm-scroller) {
    font-family: var(--font-mono);
    font-variant-ligatures: none;
    line-height: 1.65;
    padding-block: var(--sp-3);
  }
  .editor :global(.cm-gutters) {
    background: transparent;
    border: 0;
    color: var(--text-3);
  }
  .editor :global(.cm-lineNumbers .cm-gutterElement) {
    min-width: 2.6em;
    padding: 0 0.7em 0 0;
  }
  .editor :global(.cm-activeLine) {
    background: color-mix(in oklab, var(--text) 4%, transparent);
  }
  .editor :global(.cm-cursor) {
    border-left: 2px solid var(--text);
  }
  .editor :global(.cm-editor .cm-selectionBackground) {
    background: color-mix(in oklab, var(--text) 22%, transparent) !important;
  }
  .editor :global(.cm-matchingBracket) {
    background: color-mix(in oklab, var(--text) 18%, transparent);
    outline: 0;
  }
  .editor :global(.cm-word) {
    font-weight: 700;
  }
  .editor :global(.cm-note) {
    color: var(--text-3);
  }
  .editor :global(.ink-token) {
    color: var(--c-token);
  }
  .editor :global(.ink-param) {
    color: color-mix(in oklab, var(--c-param) 82%, var(--text));
  }
  .editor :global(.ink-grad) {
    color: var(--c-grad);
  }
  .editor :global(.ink-prob) {
    color: var(--c-prob);
  }
  .editor :global(.cm-line.cm-mark-now) {
    background: color-mix(in oklab, var(--text) 16%, transparent);
    box-shadow: inset 3px 0 0 var(--text);
  }
  .editor :global(.cm-line.cm-mark-error) {
    background: color-mix(in oklab, var(--c-grad) 20%, transparent);
    box-shadow: inset 3px 0 0 var(--c-grad);
  }
  @media (max-width: 40rem) {
    /* iOS zooms into a field whose text is smaller than 16px. */
    .editor :global(.cm-editor) {
      font-size: 1rem;
    }
  }
</style>
