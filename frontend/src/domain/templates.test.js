import { expect, test } from 'vitest';
import { buildLabelTemplateMarkup } from './templates';

const jar = (params) => buildLabelTemplateMarkup({
  template_id: 'spice_jar', width: 600, height: 300,
  params: { style: 'jar_apothecary', title: 'CURRY', header_text: 'PREMIUM', subtitle_text: 'Hot', ...params },
});

test('boolean template switches show their sections', () => {
  const markup = jar({ show_header: true, show_subtitle: true });
  expect(markup).toContain('PREMIUM');
  expect(markup).toContain('Hot');
});

test('switches saved as text by the old text field still work', () => {
  // Projects edited before the field became a checkbox hold "true"/"false".
  expect(jar({ show_header: 'true', show_subtitle: 'true' })).toContain('PREMIUM');
  const hidden = jar({ show_header: 'false', show_subtitle: 'false' });
  expect(hidden).not.toContain('PREMIUM');
  expect(hidden).not.toContain('Hot');
});
