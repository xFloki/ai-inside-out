<!--
  Button: an action inside an instrument (or on the page).

    <Button onclick={train}>Train 100 steps</Button>
    <Button variant="quiet" onclick={shuffle}>New data</Button>

  A disabled Button keeps the focus (`aria-disabled`): "Check" turns itself off when it is pressed,
  and with the `disabled` attribute a keyboard user would be sent back to the top of the page.
-->
<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { HTMLButtonAttributes } from 'svelte/elements';

  interface Props extends HTMLButtonAttributes {
    /** "solid": the main action. "quiet": secondary actions. */
    variant?: 'solid' | 'quiet';
    children: Snippet;
  }

  let {
    variant = 'solid',
    children,
    type = 'button',
    disabled = false,
    onclick,
    ...rest
  }: Props = $props();

  const click: HTMLButtonAttributes['onclick'] = (event) => {
    if (disabled)
      event.preventDefault(); // also stops a form from being submitted
    else onclick?.(event);
  };
</script>

<button
  class="button"
  class:is-quiet={variant === 'quiet'}
  {type}
  {...rest}
  aria-disabled={disabled || undefined}
  onclick={click}
>
  {@render children()}
</button>

<style>
  .button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.5em;
    min-height: 2rem;
    padding: 0.3rem 0.9rem;
    border: 1px solid var(--text);
    border-radius: var(--r-ctl);
    background: var(--text);
    color: var(--surface);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    line-height: 1.2;
    cursor: pointer;
    white-space: nowrap;
    transition:
      background var(--t-fast) var(--ease),
      transform var(--t-fast) var(--ease);
  }
  .button:hover:not([aria-disabled='true']) {
    background: color-mix(in oklab, var(--text) 85%, var(--surface));
  }
  .button:active:not([aria-disabled='true']) {
    transform: translateY(1px);
  }
  .button.is-quiet {
    background: var(--surface-raised);
    color: var(--text);
    border-color: var(--line);
    font-weight: 500;
  }
  .button.is-quiet:hover:not([aria-disabled='true']) {
    background: color-mix(in oklab, var(--text) 16%, var(--surface-raised));
  }
  .button[aria-disabled='true'] {
    opacity: 0.4;
    cursor: default;
  }
</style>
