<template>
  <div class="job-check-result">
    <v-row>
      <v-col v-for="kind in ['ghost', 'scam']" :key="kind" cols="12" md="6">
        <v-card elevation="0" class="pa-5 h-100 verdict-card" :class="`verdict-${risk(kind).color}`">
          <div class="d-flex align-center justify-space-between flex-wrap mb-2" style="gap: 8px;">
            <div class="d-flex align-center" style="gap: 8px;">
              <v-icon :icon="VERDICTS[kind].icon" size="24" />
              <h3 class="text-h6 font-weight-bold">{{ VERDICTS[kind].title }}</h3>
            </div>
            <v-chip :color="risk(kind).color" variant="flat" size="small" :prepend-icon="risk(kind).icon" class="font-weight-bold">
              {{ risk(kind).label }} risk
            </v-chip>
          </div>
          <p class="text-body-2 text-medium-emphasis mb-1">{{ VERDICTS[kind].explainer }}</p>
          <p class="text-body-2 font-weight-medium mb-4">{{ riskSummary(check.red_flags, kind) }}</p>

          <div v-for="(flag, i) in flagsOf(kind)" :key="`${kind}-${i}`" class="flag mb-3">
            <div class="d-flex align-start" style="gap: 8px;">
              <v-icon icon="mdi-flag-outline" size="18" :color="risk(kind).color === 'success' ? 'warning' : risk(kind).color" class="mt-1" />
              <div>
                <div class="text-body-2 font-weight-medium">{{ flag.signal }}</div>
                <div class="text-caption text-medium-emphasis">{{ flagStrength(flag.weight) }}</div>
                <blockquote v-if="flag.quote" class="flag-quote mt-1">“{{ flag.quote }}”</blockquote>
              </div>
            </div>
          </div>

          <div v-if="greensOf(kind).length" class="mt-4">
            <div class="text-subtitle-2 font-weight-bold mb-2">Reassuring signs</div>
            <div v-for="(flag, i) in greensOf(kind)" :key="`g-${kind}-${i}`" class="d-flex align-start mb-2" style="gap: 8px;">
              <v-icon icon="mdi-check-circle-outline" size="18" color="success" class="mt-1" />
              <div>
                <div class="text-body-2">{{ flag.signal }}</div>
                <blockquote v-if="flag.quote" class="flag-quote mt-1">“{{ flag.quote }}”</blockquote>
              </div>
            </div>
          </div>
        </v-card>
      </v-col>
    </v-row>

    <v-alert
      v-if="check.report_links?.length"
      :type="check.scam_risk === 'high' ? 'error' : 'warning'"
      variant="tonal"
      class="mt-4"
      icon="mdi-shield-alert-outline"
    >
      <div class="font-weight-bold mb-1">Be careful before sharing anything with this employer</div>
      <div class="text-body-2 mb-2">
        Never pay money, buy equipment, deposit a cheque, or share bank or ID details to get a job.
        If you think this posting is fraudulent, you can report it to the job board where you found it, or to:
      </div>
      <ul class="report-links">
        <li v-for="link in check.report_links" :key="link.url">
          <a :href="link.url" target="_blank" rel="noopener noreferrer">{{ link.label }}</a>
        </li>
      </ul>
    </v-alert>

    <v-card v-if="check.questions_to_ask?.length" elevation="0" class="pa-5 mt-4 verdict-card">
      <div class="d-flex align-center mb-3" style="gap: 8px;">
        <v-icon icon="mdi-comment-question-outline" color="primary" size="24" />
        <h3 class="text-h6 font-weight-bold">Questions to ask the recruiter</h3>
      </div>
      <ol class="questions">
        <li v-for="(q, i) in check.questions_to_ask" :key="i" class="text-body-2 mb-2">{{ q }}</li>
      </ol>
    </v-card>

    <p class="text-caption text-medium-emphasis mt-4">
      These are risk signals, not proof. Many legitimate postings show one or two of them, and a clean
      result doesn't guarantee a role is real. Use them to decide what to ask before you invest your time.
    </p>
  </div>
</template>

<script setup>
import { VERDICTS, flagStrength, riskMeta, riskSummary } from '../utils/jobCheck'

const props = defineProps({
  check: { type: Object, required: true },
})

function risk(kind) {
  return riskMeta(kind, props.check[`${kind}_risk`])
}
function flagsOf(kind) {
  return (props.check.red_flags || []).filter((f) => f.type === kind)
}
function greensOf(kind) {
  return (props.check.green_flags || []).filter((f) => f.type === kind)
}
</script>

<style scoped>
.verdict-card {
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity)) !important;
  border-top-width: 4px !important;
}
.verdict-success { border-top-color: rgb(var(--v-theme-success)) !important; }
.verdict-warning { border-top-color: rgb(var(--v-theme-warning)) !important; }
.verdict-error { border-top-color: rgb(var(--v-theme-error)) !important; }
.flag-quote {
  border-left: 3px solid rgba(var(--v-theme-on-surface), 0.2);
  background: rgba(var(--v-theme-warning), 0.08);
  padding: 4px 10px;
  font-size: 0.85rem;
  font-style: italic;
  border-radius: 0 6px 6px 0;
  word-break: break-word;
}
.report-links,
.questions {
  padding-left: 1.25rem;
}
</style>
