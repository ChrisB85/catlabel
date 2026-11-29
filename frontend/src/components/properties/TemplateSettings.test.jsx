import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import TemplateSettings from './TemplateSettings';

let root, container;
beforeEach(() => {
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;
  container = document.createElement('div'); document.body.append(container); root = createRoot(container);
});
afterEach(async () => { await act(() => root.unmount()); container.remove(); });

const mount = (params, onChangeParams) => act(() => root.render(
  <TemplateSettings
    layout={{ activeTemplate: { id: 'spice_jar', params }, htmlContent: '' }}
    onEject={() => {}} onChangeParams={onChangeParams} onPickIcon={() => {}} onFormat={() => {}} onChangeHtml={() => {}}
  />,
));

test('boolean fields are checkboxes that send real booleans', async () => {
  const onChangeParams = vi.fn();
  await mount({ show_header: false, show_subtitle: 'true' }, onChangeParams);
  const header = container.querySelector('input[name=show_header]');
  const subtitle = container.querySelector('input[name=show_subtitle]');
  expect(header.type).toBe('checkbox');
  expect(header.checked).toBe(false);
  expect(subtitle.checked).toBe(true);
  await act(() => header.click());
  expect(onChangeParams).toHaveBeenCalledWith({ show_header: true });
});
