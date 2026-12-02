import type { CompanyProfile } from './company'

type DataRecord = Record<string, unknown>
type FontStyle = 'normal' | 'bold' | 'italic'

const PAGE_WIDTH = 210
const PAGE_HEIGHT = 297
const MARGIN = 18
const CONTENT_WIDTH = PAGE_WIDTH - MARGIN * 2
const CONTENT_BOTTOM = 276

const COLORS = {
  ink: [30, 32, 43] as const,
  muted: [101, 105, 119] as const,
  lightMuted: [133, 137, 149] as const,
  purple: [91, 77, 151] as const,
  palePurple: [240, 237, 249] as const,
  line: [219, 220, 226] as const,
  wash: [247, 247, 250] as const,
  green: [44, 119, 96] as const,
  amber: [148, 105, 35] as const,
  red: [154, 67, 76] as const,
}

function record(value: unknown): DataRecord | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as DataRecord : null
}

function records(value: unknown): DataRecord[] {
  if (!Array.isArray(value)) return []
  return value.filter((item): item is DataRecord => Boolean(item) && typeof item === 'object' && !Array.isArray(item))
}

function items(value: unknown): DataRecord[] {
  return records(record(value)?.items)
}

function text(value: unknown, fallback = 'Not reported'): string {
  if (typeof value === 'string' && value.trim()) return value.trim()
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  return fallback
}

function nonemptyStrings(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string' && item.trim().length > 0).map((item) => item.trim()) : []
}

function printable(value: string): string {
  return value
    .replace(/[\u2010-\u2015]/g, '-')
    .replace(/[\u2018\u2019]/g, "'")
    .replace(/[\u201c\u201d]/g, '"')
    .replace(/\u2026/g, '...')
    .replace(/[\u2022\u00b7]/g, '-')
    .replace(/\u00a0/g, ' ')
}

function safePublicUrl(value: unknown): string | null {
  if (typeof value !== 'string') return null
  try {
    const url = new URL(value)
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) return null
    const sensitiveParameter = /(?:token|secret|signature|credential|auth|password|api[_-]?key|access[_-]?key|^key$|key[_-]?pair[_-]?id|^policy$|^sig$|^expires$|x-amz-|x-goog-|awsaccesskeyid|googleaccessid)/i
    for (const key of url.searchParams.keys()) {
      if (sensitiveParameter.test(key)) return null
    }
    if (sensitiveParameter.test(url.hash)) return null
    return url.toString()
  } catch {
    return null
  }
}

function companyRegistryUrl(profile: CompanyProfile, suffix = '') {
  const number = encodeURIComponent(profile.register_id)
  return `https://find-and-update.company-information.service.gov.uk/company/${number}${suffix}`
}

function formatDate(value: unknown): string {
  if (typeof value !== 'string' || !value.trim()) return 'Not reported'
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return value
  return new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', ...(value.includes('T') ? { timeStyle: 'short' as const } : {}) }).format(parsed)
}

function addressLines(value: unknown): string[] {
  const address = record(value)
  if (!address) return []
  const order = ['care_of', 'po_box', 'address_line_1', 'address_line_2', 'locality', 'region', 'postal_code', 'country']
  return order.flatMap((key) => {
    const item = address[key]
    return typeof item === 'string' && item.trim() ? [item.trim()] : []
  })
}

function latestRegistryData(profile: CompanyProfile): DataRecord {
  const latest = profile.snapshots[0]
  return record(record(latest?.data.registry_profile)?.data) || {}
}

function latestIntelligence(profile: CompanyProfile): DataRecord {
  return record(profile.snapshots[0]?.data.intelligence) || {}
}

function cleanSummary(profile: CompanyProfile): string {
  const report = [...profile.reports].sort((a, b) => b.generated_at.localeCompare(a.generated_at))[0]
  const summaryObject = record(latestIntelligence(profile).executive_summary)
  const textFromSnapshot = text(summaryObject?.text, '')
  let summary = textFromSnapshot || (report?.body || '').trim()
  summary = summary
    .replace(/^Preliminary AI-generated summary\s*\n\n/i, '')
    .replace(/^Preliminary official registry summary\s*\n\n/i, '')
    .replace(/^Registry-only fallback - AI analysis unavailable\s*\n\n/i, '')
    .replace(/\n\nCore fields were mapped from the captured registry record\.[\s\S]*$/i, '')
    .replace(/\n\nOnly deterministic facts mapped from captured official registry fields are included\.[\s\S]*$/i, '')
    .replace(/\n\n(?:The summary has not been semantically verified\. )?Findings require qualified human verification before legal reliance\.?\s*$/i, '')
    .trim()
  return summary || 'No saved executive summary is available in this profile.'
}

function statusColor(state: string): readonly [number, number, number] {
  if (state === 'supported' || state === 'complete' || state === 'current') return COLORS.green
  if (state === 'conflicting' || state === 'incomplete' || state === 'historical' || state === 'current_registry') return COLORS.amber
  if (state === 'unavailable' || state === 'unverified') return COLORS.red
  return COLORS.muted
}

/**
 * Creates a client-side PDF using only the supplied saved company profile.
 * No provider, backend, authentication, or database request is performed here.
 */
export async function createCompanyResearchReportPdf(profile: CompanyProfile): Promise<Uint8Array> {
  const { jsPDF } = await import('jspdf')
  const pdf = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4', compress: true, putOnlyUsedFonts: true })
  const registry = latestRegistryData(profile)
  const intelligence = latestIntelligence(profile)
  const executiveSummary = record(intelligence.executive_summary)
  const governance = record(registry.governance) || {}
  const filings = record(registry.filings) || {}
  const risk = record(registry.risk) || {}
  const officersCollection = record(governance.officers)
  const pscCollection = record(governance.significant_control)
  const chargesCollection = record(risk.charges)
  const insolvencyCollection = record(risk.insolvency)
  const officerItems = items(officersCollection)
  const pscItems = items(pscCollection)
  const chargeItems = items(chargesCollection)
  const filingItems = items(filings)
  const insolvencyItems = items(insolvencyCollection)
  const latestReport = [...profile.reports].sort((a, b) => b.generated_at.localeCompare(a.generated_at))[0]
  const snapshot = profile.snapshots[0]
  const savedSummary = cleanSummary(profile)
  const summaryAvailable = savedSummary !== 'No saved executive summary is available in this profile.'
  const summaryOrigin = summaryAvailable
    ? text(executiveSummary?.origin, intelligence.analysis_mode === 'registry_only_fallback' ? 'official_registry' : latestReport ? 'saved_report' : 'AI interpretation')
    : 'unavailable'
  const pageCountBeforeFinalization = () => pdf.getNumberOfPages()

  let y = 28
  let contentPage = 1
  const pageMarginRight = PAGE_WIDTH - MARGIN

  function drawHeader(pageNumber: number) {
    pdf.setFillColor(...COLORS.purple)
    pdf.rect(0, 0, PAGE_WIDTH, 3.2, 'F')
    pdf.setFont('helvetica', 'bold')
    pdf.setFontSize(8)
    pdf.setTextColor(...COLORS.purple)
    pdf.text('COMPANYSCOPE', MARGIN, 13)
    pdf.setFont('helvetica', 'normal')
    pdf.setTextColor(...COLORS.muted)
    pdf.text('CORPORATE INTELLIGENCE', pageMarginRight, 13, { align: 'right' })
    pdf.setDrawColor(...COLORS.line)
    pdf.setLineWidth(0.25)
    pdf.line(MARGIN, 17, pageMarginRight, 17)
    if (pageNumber > 1) y = 25
  }

  function addPage() {
    pdf.addPage()
    contentPage += 1
    drawHeader(contentPage)
    y = 25
  }

  function ensureSpace(height: number) {
    if (y + height > CONTENT_BOTTOM) addPage()
  }

  function drawParagraph(value: string, options: { size?: number; style?: FontStyle; color?: readonly [number, number, number]; indent?: number; gapAfter?: number } = {}) {
    const size = options.size ?? 10
    const style = options.style ?? 'normal'
    const indent = options.indent ?? 0
    const lineStep = size * 0.43
    pdf.setFont('times', style)
    pdf.setFontSize(size)
    pdf.setTextColor(...(options.color || COLORS.ink))
    const lines = pdf.splitTextToSize(printable(value), CONTENT_WIDTH - indent) as string[]
    for (const line of lines) {
      ensureSpace(lineStep + 0.5)
      pdf.text(line, MARGIN + indent, y)
      y += lineStep
    }
    y += options.gapAfter ?? 2.4
  }

  function drawBullet(value: string, color: readonly [number, number, number] = COLORS.purple) {
    const size = 9.5
    const lineStep = size * 0.44
    pdf.setFont('times', 'normal')
    pdf.setFontSize(size)
    pdf.setTextColor(...COLORS.ink)
    const lines = pdf.splitTextToSize(printable(value), CONTENT_WIDTH - 8) as string[]
    const blockHeight = lines.length * lineStep + 1.8
    if (y + blockHeight > CONTENT_BOTTOM) addPage()
    for (let index = 0; index < lines.length; index += 1) {
      if (index === 0) {
        pdf.setFillColor(...color)
        pdf.circle(MARGIN + 1.4, y - 1.05, 0.75, 'F')
      }
      pdf.text(lines[index], MARGIN + 6, y)
      y += lineStep
    }
    y += 1.8
  }

  function drawSection(title: string, subtitle?: string) {
    ensureSpace(subtitle ? 18 : 13)
    y += 4
    pdf.setFont('helvetica', 'bold')
    pdf.setFontSize(13)
    pdf.setTextColor(...COLORS.ink)
    pdf.text(printable(title), MARGIN, y)
    y += 2.5
    pdf.setDrawColor(...COLORS.purple)
    pdf.setLineWidth(0.65)
    pdf.line(MARGIN, y, MARGIN + 17, y)
    y += 5
    if (subtitle) drawParagraph(subtitle, { size: 8.5, color: COLORS.muted, gapAfter: 2 })
  }

  function drawSubheading(title: string, meta?: string) {
    ensureSpace(meta ? 13 : 10)
    y += 2
    pdf.setFont('helvetica', 'bold')
    pdf.setFontSize(9)
    pdf.setTextColor(...COLORS.purple)
    pdf.text(printable(title.toLocaleUpperCase('en-GB')), MARGIN, y)
    y += 4
    if (meta) drawParagraph(meta, { size: 8, color: COLORS.muted, gapAfter: 1.5 })
  }

  function drawKeyValue(label: string, value: string) {
    const labelWidth = 45
    pdf.setFont('times', 'normal')
    pdf.setFontSize(9.2)
    const lines = pdf.splitTextToSize(printable(value), CONTENT_WIDTH - labelWidth - 8) as string[]
    const rowHeight = Math.max(8, lines.length * 4.1 + 4)
    ensureSpace(rowHeight)
    pdf.setFillColor(255, 255, 255)
    pdf.rect(MARGIN, y - 4, CONTENT_WIDTH, rowHeight, 'F')
    pdf.setFont('helvetica', 'normal')
    pdf.setFontSize(8)
    pdf.setTextColor(...COLORS.muted)
    pdf.text(printable(label), MARGIN + 2, y + 0.2)
    pdf.setFont('times', 'normal')
    pdf.setFontSize(9.2)
    pdf.setTextColor(...COLORS.ink)
    lines.forEach((line, index) => pdf.text(line, MARGIN + labelWidth, y + 0.2 + index * 4.1))
    y += rowHeight
    pdf.setDrawColor(...COLORS.line)
    pdf.setLineWidth(0.18)
    pdf.line(MARGIN, y - 1.2, pageMarginRight, y - 1.2)
  }

  function drawRecordCard(title: string, meta: string, details: string[], link?: { label: string; url: string } | null) {
    pdf.setFont('times', 'bold')
    pdf.setFontSize(10.5)
    pdf.setTextColor(...COLORS.ink)
    const titleLines = pdf.splitTextToSize(printable(title), CONTENT_WIDTH - 5) as string[]
    pdf.setFont('helvetica', 'normal')
    pdf.setFontSize(7.7)
    const metaLines = pdf.splitTextToSize(printable(meta), CONTENT_WIDTH - 6) as string[]
    const headerHeight = Math.max(12, titleLines.length * 4.3 + metaLines.length * 3.5 + 2.5)
    ensureSpace(headerHeight + 4)
    const top = y - 2
    pdf.setFillColor(...COLORS.wash)
    pdf.roundedRect(MARGIN, top, CONTENT_WIDTH, headerHeight, 1.6, 1.6, 'F')
    pdf.setFont('times', 'bold')
    pdf.setFontSize(10.5)
    pdf.setTextColor(...COLORS.ink)
    titleLines.forEach((line) => {
      pdf.text(line, MARGIN + 3, y + 2)
      y += 4.3
    })
    pdf.setFont('helvetica', 'normal')
    pdf.setFontSize(7.7)
    pdf.setTextColor(...COLORS.muted)
    metaLines.forEach((line) => {
      pdf.text(line, MARGIN + 3, y + 1.5)
      y += 3.5
    })
    y += 1
    for (const detail of details) drawParagraph(detail, { size: 8.8, indent: 3, color: COLORS.ink, gapAfter: 1.2 })
    if (link) drawLink(link.label, link.url, 3)
    y += 2.5
    if (y > top) {
      pdf.setDrawColor(...COLORS.line)
      pdf.setLineWidth(0.2)
      pdf.line(MARGIN + 3, Math.min(y - 1, CONTENT_BOTTOM - 1), pageMarginRight - 3, Math.min(y - 1, CONTENT_BOTTOM - 1))
    }
  }

  function drawLink(label: string, url: string, indent = 0) {
    const safeUrl = safePublicUrl(url)
    if (!safeUrl) {
      drawParagraph(label, { size: 8, color: COLORS.lightMuted, indent, gapAfter: 1 })
      return
    }
    const size = 8.3
    const lineStep = 3.8
    pdf.setFont('helvetica', 'normal')
    pdf.setFontSize(size)
    const lines = pdf.splitTextToSize(printable(label), CONTENT_WIDTH - indent) as string[]
    for (const line of lines) {
      ensureSpace(lineStep)
      pdf.setTextColor(...COLORS.purple)
      pdf.textWithLink(line, MARGIN + indent, y, { url: safeUrl })
      y += lineStep
    }
    y += 1.3
  }

  function sourceFor(id: string) {
    return profile.sources.find((source) => source.id === id)
  }

  function drawEvidenceReferences(evidence: unknown) {
    const references = records(evidence)
    if (!references.length) {
      drawParagraph('No source reference is recorded for this finding.', { size: 8, color: COLORS.lightMuted, indent: 3, gapAfter: 1 })
      return
    }
    for (const reference of references) {
      const sourceId = text(reference.source_id, '')
      const source = sourceFor(sourceId)
      const sourceTitle = source?.title || source?.publisher || `Source ${sourceId.slice(0, 8) || 'not retained'}`
      const availability = source?.availability_status ? ` | ${source.availability_status.replaceAll('_', ' ')}` : ''
      const retrieved = source?.retrieved_at ? ` | Retrieved ${formatDate(source.retrieved_at)}` : ''
      const link = safePublicUrl(source?.canonical_url)
      drawParagraph(`Evidence: ${sourceTitle}${availability}${retrieved}`, { size: 8, color: COLORS.muted, indent: 3, gapAfter: 0.5 })
      if (link) drawLink(`Open source: ${source?.publisher || sourceTitle}`, link, 3)
      else drawParagraph(`Source URL unavailable or excluded for security | ID ${sourceId || 'not retained'}`, { size: 7.6, color: COLORS.lightMuted, indent: 3, gapAfter: 1 })
      if (typeof reference.locator === 'string' && reference.locator.trim()) {
        drawParagraph(`Locator: ${reference.locator.trim().slice(0, 260)}`, { size: 7.6, color: COLORS.lightMuted, indent: 3, gapAfter: 1 })
      }
    }
  }

  function collectionSummary(collection: DataRecord | null | undefined, captured: number, totalKey = 'total_count') {
    if (!collection) return `Unavailable | ${captured} captured`
    const retrieval = record(collection.retrieval)
    const reported = retrieval?.[totalKey]
    const total = typeof reported === 'number' ? ` | ${reported} reported` : ''
    return `${text(collection.status, 'unavailable').replaceAll('_', ' ')} | ${captured} captured${total}`
  }

  function drawFooter() {
    const pages = pageCountBeforeFinalization()
    for (let pageNumber = 1; pageNumber <= pages; pageNumber += 1) {
      pdf.setPage(pageNumber)
      pdf.setDrawColor(...COLORS.line)
      pdf.setLineWidth(0.22)
      pdf.line(MARGIN, 284, pageMarginRight, 284)
      pdf.setFont('helvetica', 'normal')
      pdf.setFontSize(7)
      pdf.setTextColor(...COLORS.muted)
      pdf.text('CompanyScope | Human review required', MARGIN, 289)
      pdf.text(`Page ${pageNumber}`, pageMarginRight, 289, { align: 'right' })
    }
  }

  // Cover page
  pdf.setFillColor(...COLORS.purple)
  pdf.rect(0, 0, PAGE_WIDTH, 4, 'F')
  pdf.setFillColor(...COLORS.palePurple)
  pdf.rect(0, 4, 7, PAGE_HEIGHT - 4, 'F')
  pdf.setFillColor(255, 255, 255)
  pdf.roundedRect(MARGIN, 24, 11, 11, 2, 2, 'F')
  pdf.setFillColor(...COLORS.purple)
  pdf.roundedRect(MARGIN + 2, 26, 2, 6, 0.5, 0.5, 'F')
  pdf.roundedRect(MARGIN + 5, 25, 2, 8, 0.5, 0.5, 'F')
  pdf.roundedRect(MARGIN + 8, 27, 2, 5, 0.5, 0.5, 'F')
  pdf.setFont('helvetica', 'bold')
  pdf.setFontSize(12)
  pdf.setTextColor(...COLORS.ink)
  pdf.text('CompanyScope', MARGIN + 15, 31.5)
  pdf.setFont('helvetica', 'normal')
  pdf.setFontSize(8)
  pdf.setTextColor(...COLORS.muted)
  pdf.text('CORPORATE INTELLIGENCE', pageMarginRight, 31.5, { align: 'right' })

  pdf.setFont('helvetica', 'bold')
  pdf.setFontSize(8)
  pdf.setTextColor(...COLORS.purple)
  pdf.text('PRELIMINARY CORPORATE DUE DILIGENCE', MARGIN, 75)
  pdf.setFont('times', 'bold')
  const coverTitleSize = profile.name.length > 100 ? 16 : profile.name.length > 72 ? 19 : profile.name.length > 48 ? 23 : 27
  const coverTitleLineStep = coverTitleSize * 0.44
  pdf.setFontSize(coverTitleSize)
  pdf.setTextColor(...COLORS.ink)
  const titleLines = pdf.splitTextToSize(printable(profile.name), 158) as string[]
  let coverY = 91
  titleLines.forEach((line) => {
    pdf.text(line, MARGIN, coverY)
    coverY += coverTitleLineStep
  })
  pdf.setFont('times', 'normal')
  pdf.setFontSize(17)
  pdf.setTextColor(...COLORS.muted)
  pdf.text('Corporate research report', MARGIN, coverY + 2)

  const latestRegistry = latestRegistryData(profile)
  const coverDetails = [
    ['Company number', profile.register_id],
    ['Jurisdiction', profile.jurisdiction || 'Not reported'],
    ['Legal form', profile.legal_form || text(latestRegistry.type, 'Not reported')],
    ['Register status', profile.status || text(latestRegistry.company_status, 'Not reported')],
    ['Research captured', formatDate(snapshot?.captured_at || profile.last_researched_at)],
    ['Report generated', formatDate(latestReport?.generated_at)],
  ]
  const coverTop = Math.max(138, coverY + 17)
  pdf.setFillColor(...COLORS.wash)
  pdf.roundedRect(MARGIN, coverTop, CONTENT_WIDTH, 59, 2.5, 2.5, 'F')
  coverDetails.forEach(([label, value], index) => {
    const rowY = coverTop + 10 + index * 8
    pdf.setFont('helvetica', 'normal')
    pdf.setFontSize(7.5)
    pdf.setTextColor(...COLORS.muted)
    pdf.text(label.toUpperCase(), MARGIN + 6, rowY)
    pdf.setFont('times', 'normal')
    pdf.setFontSize(9.5)
    pdf.setTextColor(...COLORS.ink)
    pdf.text(printable(value), MARGIN + 52, rowY)
  })
  pdf.setFont('times', 'normal')
  pdf.setFontSize(10)
  pdf.setTextColor(...COLORS.muted)
  const coverNote = 'Prepared from the company information, reports, evidence references, and registry observations already saved in CompanyScope. This report does not initiate new research.'
  const coverLines = pdf.splitTextToSize(printable(coverNote), CONTENT_WIDTH - 4) as string[]
  pdf.text(coverLines, MARGIN, coverTop + 76)
  pdf.setFillColor(...COLORS.palePurple)
  pdf.roundedRect(MARGIN, coverTop + 95, CONTENT_WIDTH, 23, 2, 2, 'F')
  pdf.setFont('helvetica', 'bold')
  pdf.setFontSize(8)
  pdf.setTextColor(...COLORS.purple)
  pdf.text('HUMAN REVIEW REQUIRED', MARGIN + 5, coverTop + 104)
  pdf.setFont('times', 'normal')
  pdf.setFontSize(8.5)
  pdf.setTextColor(...COLORS.ink)
  pdf.text('Not legal advice. Verify material facts against current original records.', MARGIN + 5, coverTop + 111)
  // Research summary and identity
  addPage()
  drawSection('Executive summary', `Summary source: ${summaryOrigin.replaceAll('_', ' ')} | Human review required`)
  drawParagraph(savedSummary, { size: 10.2, gapAfter: 4 })
  const dueDiligence = records(intelligence.due_diligence_observations)
  const developments = records(intelligence.corporate_developments)
  const governanceInsights = records(intelligence.governance_insights)
  const evidenceConflicts = records(intelligence.evidence_conflicts)
  const unresolved = records(intelligence.unresolved_questions)
  const recommendedSteps = records(intelligence.recommended_review_steps)
  const observationSections = [
    ['Due diligence observations', dueDiligence],
    ['Corporate developments', developments],
    ['Governance and control insights', governanceInsights],
    ['Evidence conflicts', evidenceConflicts],
    ['Unresolved questions', unresolved],
    ['Recommended review steps', recommendedSteps],
  ] as const
  if (records(executiveSummary?.evidence).length) drawEvidenceReferences(executiveSummary?.evidence)
  if (observationSections.some(([, sectionItems]) => sectionItems.length > 0)) {
    drawSection('Prioritized research observations', 'These are persisted findings and interpretations from the saved research snapshot; their evidence and verification status are retained below.')
    for (const [heading, sectionItems] of observationSections) {
      if (!sectionItems.length) continue
      drawSubheading(heading)
      for (const item of sectionItems) {
        const status = text(item.verification_state, 'unverified')
        drawRecordCard(
          text(item.title, heading),
          `${text(item.priority, 'review')} priority | ${status} | saved analytical interpretation`,
          [text(item.detail, 'No supporting detail was saved.'), ...(typeof item.reasoning === 'string' && item.reasoning.trim() ? [`Reasoning: ${item.reasoning.trim()}`] : [])],
        )
        drawEvidenceReferences(item.evidence)
      }
    }
  }

  drawSection('Corporate identity and registration')
  drawKeyValue('Registered name', profile.name)
  drawKeyValue('Company number', profile.register_id)
  drawKeyValue('Jurisdiction', profile.jurisdiction || 'Not reported')
  drawKeyValue('Company status', profile.status || text(latestRegistry.company_status))
  drawKeyValue('Legal form', profile.legal_form || text(latestRegistry.type))
  drawKeyValue('Incorporated', formatDate(profile.incorporation_date || latestRegistry.date_of_creation))
  const address = addressLines(profile.registered_address || latestRegistry.registered_office_address)
  drawKeyValue('Registered office', address.length ? address.join(', ') : 'Not captured in this profile')
  const sicCodes = nonemptyStrings(latestRegistry.sic_codes)
  drawKeyValue('SIC codes', sicCodes.length ? sicCodes.join('; ') : 'Not captured in this profile')
  const previousNames = items(latestRegistry.previous_company_names)
  if (previousNames.length) drawKeyValue('Previous names', previousNames.map((name) => `${text(name.name)} (${formatDate(name.effective_from)} to ${formatDate(name.ceased_on)})`).join('; '))
  drawLink('Open official Companies House company record', companyRegistryUrl(profile))

  // Governance and control
  drawSection('Governance and reported control', 'This is the captured register view, not a complete ownership or ultimate beneficial ownership assessment. Personal addresses and dates of birth are excluded.')
  drawKeyValue('Officer coverage', collectionSummary(officersCollection, officerItems.length, 'total_count'))
  drawKeyValue('Significant control coverage', collectionSummary(pscCollection, pscItems.length, 'total_count'))
  drawLink('View official officer register', companyRegistryUrl(profile, '/officers'))
  drawLink('View official significant-control register', companyRegistryUrl(profile, '/persons-with-significant-control'))
  if (officerItems.length) {
    drawSubheading('Directors and officers', `${officerItems.length} captured record(s) | ${text(officersCollection?.status, 'unavailable').replaceAll('_', ' ')}`)
    for (const officer of officerItems) {
      const status = text(officer.status, officer.resigned_on ? 'former' : 'current')
      const details = [
        `Role: ${text(officer.role)}`,
        `Appointed: ${formatDate(officer.appointed_on)} | Resigned: ${formatDate(officer.resigned_on)}`,
      ]
      drawRecordCard(text(officer.name), `${status} register record`, details)
    }
  } else {
    drawParagraph(`No officer entries are present in the captured collection (${text(officersCollection?.status, 'unavailable').replaceAll('_', ' ')}). This is not a statement that the company has no officers.`, { size: 9, color: COLORS.muted })
  }
  if (pscItems.length) {
    const pscStatements = pscItems.filter((psc) => psc.statement === true || psc.entity_type === 'persons-with-significant-control-statement')
    const pscControllers = pscItems.filter((psc) => psc.statement !== true && psc.entity_type !== 'persons-with-significant-control-statement')
    if (pscControllers.length) drawSubheading('Reported persons and entities with significant control', `${pscControllers.length} record(s) | ${text(pscCollection?.status, 'unavailable').replaceAll('_', ' ')}`)
    for (const psc of pscControllers) {
      const details = [
        `Reported entity type: ${text(psc.entity_type)}`,
        `Nature of control: ${nonemptyStrings(psc.natures_of_control).join('; ') || 'Not reported'}`,
        `Notified: ${formatDate(psc.notified_on)} | Ceased: ${formatDate(psc.ceased_on)}`,
      ]
      drawRecordCard(text(psc.name), `${text(psc.status, psc.ceased_on ? 'former' : 'current')} register record`, details)
    }
    if (pscStatements.length) {
      drawSubheading('PSC register statements', `${pscStatements.length} statement(s) | statements are registry notices, not named persons or entities.`)
      for (const statement of pscStatements) {
        drawRecordCard(text(statement.name), `Register statement | ${text(statement.status, 'status unavailable')}`, [
          `Statement code: ${text(statement.statement_type)}`,
          'A PSC statement does not identify a person or establish complete beneficial ownership.',
        ])
      }
    }
  } else {
    drawParagraph(`No individual or corporate control records are present in the captured collection (${text(pscCollection?.status, 'unavailable').replaceAll('_', ' ')}). An empty or unavailable response does not establish that no beneficial owner exists.`, { size: 9, color: COLORS.muted })
  }

  // Filings and risk/security observations
  drawSection('Significant filings and compliance dates', 'Descriptions are registry metadata only. Underlying documents have not been independently reviewed unless stated in the saved findings.')
  const filingRetrieval = record(filings.retrieval)
  const reportedFilingTotal = typeof filingRetrieval?.total_count === 'number' ? filingRetrieval.total_count : null
  drawKeyValue('Filing coverage', `${text(filings.status, 'unavailable').replaceAll('_', ' ')} | ${filingItems.length} captured${reportedFilingTotal === null ? '' : ` | ${reportedFilingTotal} reported`}`)
  const accounts = record(latestRegistry.accounts)
  const confirmation = record(latestRegistry.confirmation_statement)
  drawKeyValue('Accounts', `${accounts?.overdue === true ? 'Marked overdue' : accounts?.overdue === false ? 'Not marked overdue' : 'Overdue status not reported'} | Next due ${formatDate(accounts?.next_due)} | Last made up to ${formatDate(record(accounts?.last_accounts)?.made_up_to)}`)
  drawKeyValue('Confirmation statement', `${confirmation?.overdue === true ? 'Marked overdue' : confirmation?.overdue === false ? 'Not marked overdue' : 'Overdue status not reported'} | Next due ${formatDate(confirmation?.next_due)} | Last made up to ${formatDate(confirmation?.last_made_up_to)}`)
  drawLink('View official filing history', companyRegistryUrl(profile, '/filing-history'))

  const highlightedFilings = filingItems.filter((filing) => /capital|officer|accounts|confirmation|insolvency|charge|share/i.test([
    text(filing.category, ''), text(filing.type, ''), text(filing.description, ''),
  ].join(' ')))
  const selectedFilings = highlightedFilings.length ? highlightedFilings : filingItems
  if (selectedFilings.length) {
    drawSubheading('Recorded filing activity', `${selectedFilings.length} relevant record(s) selected from ${filingItems.length} captured filing(s).`)
    for (const filing of selectedFilings) {
      const descriptionValues = record(filing.description_values)
      const values = descriptionValues
        ? Object.entries(descriptionValues)
          .filter(([key]) => !/(address|date.?of.?birth|dob|personal|residential|account|sort.?code|phone|email)/i.test(key))
          .map(([key, value]) => `${key.replaceAll('_', ' ')}: ${text(value)}`).slice(0, 4)
        : []
      const annotations = records(filing.annotations).map((annotation) => text(annotation.annotation)).filter((value) => value !== 'Not reported')
      const details = [
        `Type: ${text(filing.type)} | Category: ${text(filing.category)}`,
        ...values,
        ...annotations.slice(0, 2),
        `Transaction reference: ${text(filing.transaction_id)}`,
      ]
      drawRecordCard(text(filing.description, 'Filing description not captured'), `Filed ${formatDate(filing.date)}`, details)
    }
  } else {
    drawParagraph(`No filing records were captured (${text(filings.status, 'unavailable').replaceAll('_', ' ')}).`, { size: 9, color: COLORS.muted })
  }

  drawSection('Registered charges and insolvency observations', 'Charge status is a register status. It does not establish current indebtedness, repayment, financial distress, or the amount of an underlying obligation.')
  drawKeyValue('Charge coverage', collectionSummary(chargesCollection, chargeItems.length, 'total_count'))
  drawKeyValue('Insolvency coverage', collectionSummary(insolvencyCollection, insolvencyItems.length, 'total_count'))
  drawLink('View official charge register', companyRegistryUrl(profile, '/charges'))
  const outstanding = chargeItems.filter((charge) => ['outstanding', 'part-satisfied'].includes(text(charge.status, '').toLowerCase())).length
  const satisfied = chargeItems.filter((charge) => ['satisfied', 'fully-satisfied'].includes(text(charge.status, '').toLowerCase())).length
  drawKeyValue('Charge status counts', `${outstanding} outstanding or part-satisfied | ${satisfied} satisfied | ${chargeItems.length} captured`)
  for (const charge of chargeItems) {
    const entities = records(charge.corporate_entities_entitled).map((entity) => text(entity.name)).filter((value) => value !== 'Not reported')
    const details = [
      `Status: ${text(charge.status).replaceAll('-', ' ')}`,
      `Created: ${formatDate(charge.created_on)} | Delivered: ${formatDate(charge.delivered_on)} | Marked satisfied: ${formatDate(charge.satisfied_on)}`,
      `Security description: ${text(charge.classification || charge.description || charge.particulars || charge.charge_code, 'Details not captured')}`,
      `Corporate persons entitled: ${entities.length ? entities.join('; ') : 'Not reported'}`,
      'Review the registered instrument and later filings to determine the security scope and present legal effect.',
    ]
    drawRecordCard(`Charge ${text(charge.charge_number, text(charge.official_identifier))}`, `Registered security interest | ${text(charge.status).replaceAll('-', ' ')}`, details)
  }
  for (const caseItem of insolvencyItems) {
    const dates = records(caseItem.dates).map((date) => `${text(date.type, 'Case date')}: ${formatDate(date.date)}`)
    drawRecordCard(text(caseItem.type, 'Insolvency register record'), `Case ${text(caseItem.case_number)} | Official register observation`, dates.length ? dates : ['No proceeding dates were reported.'])
  }
  if (text(insolvencyCollection?.status, 'unavailable') === 'unavailable') {
    drawParagraph('Insolvency information was unavailable in this capture. An unavailable or missing response is not evidence that no proceedings exist.', { size: 9, color: COLORS.muted })
  } else if (text(insolvencyCollection?.status, 'unavailable') === 'confirmed_empty') {
    drawParagraph('No insolvency cases were listed in this completed response. This does not establish financial health.', { size: 9, color: COLORS.muted })
  }

  // Evidence-linked findings
  drawSection('Evidence-linked findings', `${profile.findings.length} finding(s) are saved. Statuses show persisted verification dispositions; deterministic quote matching does not prove semantic support.`)
  if (profile.findings.length) {
    for (const finding of profile.findings) {
      ensureSpace(16)
      pdf.setFont('helvetica', 'bold')
      pdf.setFontSize(7.5)
      pdf.setTextColor(...statusColor(finding.verification_state))
      pdf.text(printable(`${finding.verification_state} | ${finding.category}`.toUpperCase()), MARGIN, y)
      y += 4.5
      drawParagraph(finding.claim, { size: 10, style: 'bold', gapAfter: 1.5 })
      if (finding.reasoning) drawParagraph(finding.reasoning, { size: 8.7, color: COLORS.muted, gapAfter: 1 })
      drawEvidenceReferences(finding.evidence)
      y += 2
    }
  } else {
    drawParagraph('No findings are saved for this company profile.', { size: 9, color: COLORS.muted })
  }

  // Source register and coverage limitations
  drawSection('Source references and coverage')
  const registryLinks = [
    ['Companies House company record', companyRegistryUrl(profile)],
    ['Companies House filing history', companyRegistryUrl(profile, '/filing-history')],
    ['Companies House officer register', companyRegistryUrl(profile, '/officers')],
    ['Companies House significant-control register', companyRegistryUrl(profile, '/persons-with-significant-control')],
    ['Companies House charge register', companyRegistryUrl(profile, '/charges')],
  ]
  for (const [label, url] of registryLinks) drawLink(label, url)
  if (profile.sources.length) {
    drawSubheading('Saved external and registry evidence', `${profile.sources.length} source record(s) are linked to this profile.`)
    for (const source of profile.sources) {
      const title = source.title || source.publisher || 'Evidence source'
      const meta = `${source.source_type.replaceAll('_', ' ')} | ${source.availability_status.replaceAll('_', ' ')} | retrieved ${formatDate(source.retrieved_at)}`
      drawParagraph(`${title} | ${meta}`, { size: 8.5, color: COLORS.ink, gapAfter: 0.7 })
      const url = safePublicUrl(source.canonical_url)
      if (url) drawLink(`Open ${source.publisher || title}`, url, 2)
      else drawParagraph(`No safe public URL available | source ID ${source.id}`, { size: 7.6, color: COLORS.lightMuted, indent: 2, gapAfter: 1.5 })
    }
  } else {
    drawParagraph('No saved source records are present in this profile. Official registry page links above identify current register pages and may differ from the captured snapshot.', { size: 9, color: COLORS.muted })
  }
  drawSubheading('Capture dates and completeness')
  drawKeyValue('Latest snapshot', snapshot ? `Version ${snapshot.version} | captured ${formatDate(snapshot.captured_at)}` : 'No snapshot is present in this profile.')
  drawKeyValue('Latest research report', latestReport ? `${latestReport.title} | generated ${formatDate(latestReport.generated_at)}` : 'No saved research report is present in this profile.')
  const latestRun = [...profile.research_runs].sort((a, b) => b.started_at.localeCompare(a.started_at))[0]
  drawKeyValue('Latest research run', latestRun ? `${latestRun.status} | started ${formatDate(latestRun.started_at)} | finished ${formatDate(latestRun.finished_at)}` : 'No research run is present in this profile.')
  drawKeyValue('Research runs', String(profile.research_runs.length))
  drawKeyValue('Evidence availability', `${profile.sources.filter((source) => source.availability_status === 'accessible_at_retrieval').length} accessible at retrieval | ${profile.sources.filter((source) => source.availability_status === 'unavailable').length} unavailable | ${profile.sources.filter((source) => source.availability_status === 'unchecked').length} unchecked`)
  for (const [label, collection, count] of [
    ['Officer records', officersCollection, officerItems.length],
    ['Significant-control records', pscCollection, pscItems.length],
    ['Filing records', filings, filingItems.length],
    ['Charge records', chargesCollection, chargeItems.length],
    ['Insolvency records', insolvencyCollection, insolvencyItems.length],
  ] as const) {
    drawKeyValue(label, collectionSummary(collection, count))
  }

  drawSection('Important limitations')
  const limitations = [
    'This report reproduces information already saved in CompanyScope. It does not query live registers or confirm whether records changed after the latest capture.',
    `Research freshness is measured from the saved capture: ${formatDate(snapshot?.captured_at || profile.last_researched_at)}. Individual external sources may have different publication and retrieval dates.`,
    'AI-generated statements are interpretations and may be incomplete or wrong. A quoted passage or matching excerpt alone does not establish that it supports a claim.',
    'Companies House register information is not a complete ownership, financial health, debt balance, or legal-status assessment. Confirm material matters in original documents and current records.',
  ]
  limitations.forEach((limitation) => drawBullet(limitation, COLORS.purple))
  const savedCoverageLimitations = nonemptyStrings(intelligence.coverage_limitations)
  const savedAnalysisLimitations = nonemptyStrings(intelligence.analysis_limitations)
  if (savedCoverageLimitations.length) {
    drawSubheading('Saved coverage limitations')
    savedCoverageLimitations.forEach((limitation) => drawBullet(limitation, COLORS.amber))
  }
  if (savedAnalysisLimitations.length) {
    drawSubheading('Saved analysis limitations')
    savedAnalysisLimitations.forEach((limitation) => drawBullet(limitation, COLORS.amber))
  }

  drawFooter()
  pdf.setProperties({
    title: `CompanyScope Corporate Intelligence Report - ${profile.name}`,
    subject: `Preliminary corporate research for ${profile.register_id}`,
    author: 'CompanyScope',
    creator: 'CompanyScope client-side PDF export',
  })
  return new Uint8Array(pdf.output('arraybuffer'))
}

export async function companyResearchPdfBlob(profile: CompanyProfile): Promise<Blob> {
  const bytes = await createCompanyResearchReportPdf(profile)
  return new Blob([bytes.buffer as ArrayBuffer], { type: 'application/pdf' })
}

export function companyResearchPdfFileName(profile: CompanyProfile): string {
  const name = profile.name
    .normalize('NFKD')
    .replace(/[^\p{L}\p{N}]+/gu, '-')
    .replace(/^-|-$/g, '')
    .toLowerCase()
    .slice(0, 60)
  return `companyscope-${name || profile.register_id}-due-diligence.pdf`
}
