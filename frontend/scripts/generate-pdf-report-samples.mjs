import { mkdir, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { createCompanyResearchReportPdf, companyResearchPdfFileName } from '../src/lib/researchReportPdf.ts'
import { makeResearchReportPdfFixture } from '../tests/fixtures/researchReportPdfFixture.ts'

const outputDirectory = resolve(process.argv[2] || join(tmpdir(), 'companyscope-pdf-report-samples'))
await mkdir(outputDirectory, { recursive: true })

const samples = [
  ['representative', makeResearchReportPdfFixture()],
  ['long-company-name', makeResearchReportPdfFixture({ longName: true })],
  ['large-dataset', makeResearchReportPdfFixture({ large: true })],
  ['incomplete-profile', makeResearchReportPdfFixture({ incomplete: true })],
]

for (const [label, profile] of samples) {
  const fileName = `${label}-${companyResearchPdfFileName(profile)}`
  const destination = join(outputDirectory, fileName)
  const bytes = await createCompanyResearchReportPdf(profile)
  await writeFile(destination, bytes)
  process.stdout.write(`${destination}\t${bytes.byteLength} bytes\n`)
}
