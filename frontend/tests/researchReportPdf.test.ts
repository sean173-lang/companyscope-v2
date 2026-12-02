import assert from 'node:assert/strict'
import test from 'node:test'
import { companyResearchPdfFileName, createCompanyResearchReportPdf } from '../src/lib/researchReportPdf.ts'
import { makeResearchReportPdfFixture } from './fixtures/researchReportPdfFixture.ts'

test('research report PDF generator emits a valid multi-page file with clickable source links', async () => {
  const profile = makeResearchReportPdfFixture()
  const bytes = await createCompanyResearchReportPdf(profile)
  const source = Buffer.from(bytes).toString('latin1')

  assert.ok(source.startsWith('%PDF-'))
  assert.ok((source.match(/\/Type \/Page\b/g) || []).length >= 2)
  assert.ok(source.includes('/Annots'))
  assert.ok(source.includes('https://example.org/research/1'))
  assert.equal(source.includes('X-Amz-Signature'), false)
  assert.equal(companyResearchPdfFileName(profile), 'companyscope-example-corporate-holdings-limited-due-diligence.pdf')
})

test('long names, large datasets and incomplete profiles still generate PDFs', async () => {
  const longName = await createCompanyResearchReportPdf(makeResearchReportPdfFixture({ longName: true }))
  const large = await createCompanyResearchReportPdf(makeResearchReportPdfFixture({ large: true }))
  const incomplete = await createCompanyResearchReportPdf(makeResearchReportPdfFixture({ incomplete: true }))

  assert.ok(longName.byteLength > 1_000)
  assert.ok((Buffer.from(large).toString('latin1').match(/\/Type \/Page\b/g) || []).length > 5)
  assert.ok(incomplete.byteLength > 1_000)
})
