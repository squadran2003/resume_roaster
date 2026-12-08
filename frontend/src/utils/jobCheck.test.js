import { describe, it, expect } from 'vitest'
import { flagStrength, jobCheckErrorMessage, riskMeta, riskSummary, JOB_SOURCES } from './jobCheck.js'

describe('jobCheck helpers', () => {
  it('colors ghost amber and scam red, low risk green', () => {
    expect(riskMeta('ghost', 'high').color).toBe('warning')
    expect(riskMeta('scam', 'medium').color).toBe('error')
    expect(riskMeta('scam', 'low').color).toBe('success')
    expect(riskMeta('ghost', 'bogus').label).toBe('Low')
  })

  it('always pairs color with an icon and label', () => {
    for (const kind of ['ghost', 'scam']) {
      for (const level of ['low', 'medium', 'high']) {
        const m = riskMeta(kind, level)
        expect(m.icon).toMatch(/^mdi-/)
        expect(m.label).toBeTruthy()
      }
    }
  })

  it('describes flag strength from weight', () => {
    expect(flagStrength(35)).toBe('Strong signal')
    expect(flagStrength(20)).toBe('Moderate signal')
    expect(flagStrength(5)).toBe('Weak signal')
  })

  it('summarises signals without calling the job fake', () => {
    const flags = [{ type: 'scam' }, { type: 'scam' }, { type: 'ghost' }]
    expect(riskSummary(flags, 'scam')).toBe('We found 2 signals commonly associated with job scams.')
    expect(riskSummary(flags, 'ghost')).toMatch(/1 signal commonly/)
    expect(riskSummary([], 'ghost')).toBe('No signals found.')
    expect(riskSummary(flags, 'scam')).not.toMatch(/fake/i)
  })

  it('maps API errors to friendly messages', () => {
    expect(jobCheckErrorMessage({ response: { status: 429 } }, false)).toMatch(/free account/)
    expect(jobCheckErrorMessage({ response: { status: 429 } }, true)).not.toMatch(/account/)
    expect(jobCheckErrorMessage({ response: { status: 400, data: { job_description: ['Too short.'] } } })).toBe('Too short.')
    expect(jobCheckErrorMessage({ response: { status: 400, data: { non_field_errors: ['Paste it.'] } } })).toBe('Paste it.')
    expect(jobCheckErrorMessage(new Error('network'))).toMatch(/try again/)
    expect(jobCheckErrorMessage({ response: { status: 503 } })).toMatch(/tomorrow/)
  })

  it('offers the same sources as the backend', () => {
    expect(JOB_SOURCES.map((s) => s.value)).toEqual([
      'linkedin', 'indeed', 'glassdoor', 'company_site', 'recruiter', 'job_board_other', 'other',
    ])
  })
})
