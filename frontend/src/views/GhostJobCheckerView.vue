<template>
  <MarketingPage
    eyebrow="Free Ghost Job & Scam Checker"
    title="Is This Job Even Real?"
    subtitle="Paste a job posting and get two separate checks: signs it's a ghost job the company isn't actively filling, and signs it's a scam. Spend your time on jobs that can actually call you back."
    cta-text="Check a Job Posting"
    cta-href="#check"
    :hero-note="heroNote"
    intro-heading="Stop applying to jobs that were never going to call back"
    :intro-body="introBody"
    features-heading="What the ghost job checker looks for"
    :features="features"
    :steps="steps"
    :faqs="faqs"
    :related="related"
    cta-heading="Check the next job before you apply"
    cta-subtext="Paste the posting and see its ghost-job and scam risk signals in seconds."
  >
    <section id="check" class="py-12 check-section">
      <v-container>
        <v-row justify="center">
          <v-col cols="12" md="9" lg="8">
            <v-card elevation="0" class="pa-6 form-card">
              <h2 class="text-h5 font-weight-bold mb-1">Check a job posting</h2>
              <p class="text-body-2 text-medium-emphasis mb-5">
                Copy the full posting, including any contact details and pay information.
              </p>
              <v-form ref="formRef" @submit.prevent="submit">
                <v-textarea
                  v-model="form.job_description"
                  label="Paste the job description"
                  rows="8"
                  counter
                  :rules="[req, minLength]"
                  class="mb-3"
                />
                <v-select
                  v-model="form.source"
                  :items="JOB_SOURCES"
                  label="Where did you find this job?"
                  prepend-inner-icon="mdi-map-marker-question-outline"
                  :rules="[req]"
                  class="mb-3"
                />
                <v-expansion-panels variant="accordion" class="mb-4">
                  <v-expansion-panel title="Optional details (improve the check)">
                    <v-expansion-panel-text>
                      <v-row dense>
                        <v-col cols="12" sm="6">
                          <v-text-field v-model="form.job_title" label="Job title" prepend-inner-icon="mdi-briefcase-outline" />
                        </v-col>
                        <v-col cols="12" sm="6">
                          <v-text-field v-model="form.company" label="Company" prepend-inner-icon="mdi-domain" />
                        </v-col>
                        <v-col cols="12" sm="6">
                          <v-text-field
                            v-model="form.posted_date"
                            type="date"
                            label="Date posted"
                            :max="today"
                            hint="Roles left open for months are a common ghost-job sign"
                            persistent-hint
                          />
                        </v-col>
                        <v-col cols="12" sm="6">
                          <v-text-field v-model="form.source_url" label="Link to the posting" prepend-inner-icon="mdi-link-variant" :rules="[urlRule]" />
                        </v-col>
                      </v-row>
                    </v-expansion-panel-text>
                  </v-expansion-panel>
                </v-expansion-panels>

                <v-alert v-if="error" type="error" variant="tonal" density="compact" class="mb-4">
                  {{ error }}
                  <template v-if="!auth.isAuthenticated && limitHit">
                    <router-link to="/register" class="font-weight-bold">Sign up free</router-link>
                  </template>
                </v-alert>

                <div v-if="needsTurnstile" :ref="turnstile.el" class="mb-4 d-flex justify-center"></div>

                <v-btn
                  type="submit"
                  color="primary"
                  size="large"
                  block
                  :loading="running"
                  :disabled="needsTurnstile && !turnstile.token.value"
                  prepend-icon="mdi-ghost-outline"
                >
                  Check this job
                </v-btn>
                <p v-if="!auth.isAuthenticated" class="text-caption text-medium-emphasis text-center mt-2">
                  1 free check per day without an account.
                </p>
              </v-form>
            </v-card>

            <div ref="resultRef" class="mt-6">
              <v-card v-if="running" elevation="0" class="pa-6 text-center form-card">
                <v-progress-circular indeterminate color="primary" class="mb-3" />
                <div class="text-body-1">Reading the posting for ghost-job and scam signals…</div>
              </v-card>
              <JobCheckResult v-else-if="check?.status === 'done'" :check="check" />
            </div>
          </v-col>
        </v-row>
      </v-container>
    </section>
  </MarketingPage>
</template>

<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import MarketingPage from '../components/MarketingPage.vue'
import JobCheckResult from '../components/JobCheckResult.vue'
import { useSeo } from '../composables/useSeo'
import { useJobCheck } from '../composables/useJobCheck'
import { useTurnstile } from '../composables/useTurnstile'
import { useAuthStore } from '../stores/auth'
import { siteUrl } from '../config/site'
import { brand } from '../config/brand'
import { JOB_SOURCES, MIN_JD_LENGTH } from '../utils/jobCheck'

const auth = useAuthStore()
const { check, running, error, start } = useJobCheck({ isAuthenticated: () => auth.isAuthenticated })

// Anonymous checks must pass Turnstile (signed-in users already did at login).
const turnstile = useTurnstile({ enabled: () => !auth.isAuthenticated })
const needsTurnstile = computed(() => !auth.isAuthenticated && !!turnstile.siteKey.value)

const formRef = ref(null)
const resultRef = ref(null)
const today = new Date().toISOString().slice(0, 10)
const form = reactive({
  job_description: '',
  source: null,
  job_title: '',
  company: '',
  posted_date: '',
  source_url: '',
})

const req = (v) => !!(v && String(v).trim()) || 'Required'
const minLength = (v) => (v || '').trim().length >= MIN_JD_LENGTH || `Paste at least ${MIN_JD_LENGTH} characters of the posting`
const urlRule = (v) => !v || /^https?:\/\/\S+$/i.test(v.trim()) || 'Enter a link starting with https://'
const limitHit = computed(() => /free check/.test(error.value))

async function submit() {
  const { valid } = await formRef.value.validate()
  if (!valid) return
  await start({
    job_description: form.job_description.trim(),
    source: form.source,
    job_title: form.job_title.trim(),
    company: form.company.trim(),
    source_url: form.source_url.trim(),
    posted_date: form.posted_date || null,
    ...(needsTurnstile.value ? { turnstile_token: turnstile.token.value } : {}),
  })
  if (needsTurnstile.value) turnstile.reset() // tokens are single-use
}

watch(running, async (isRunning) => {
  if (!isRunning && check.value?.status === 'done') {
    await nextTick()
    resultRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
})

const heroNote = 'Free to use — no account needed for your first check.'
const url = siteUrl('/ghost-job-checker')
const title = 'Ghost Job Checker — Is This Job Posting Real or a Scam?'
const description = 'Free ghost job and job scam checker. Paste a job posting to see signs it is a ghost job or a scam, with the exact phrases that raised each flag and questions to ask the recruiter.'

const introBody =
  `Many postings are never meant to be filled: "evergreen" roles, talent pools, and listings left up for months. Others are outright scams that ask for money or personal details. ${brand.name} reads the posting the way an experienced recruiter would, flags the specific phrases that raise concern, and keeps the two risks separate, so you know whether you're facing a slow-moving employer or a fraudster.`

const features = [
  { icon: 'mdi-ghost-outline', title: 'Ghost Job Signals', description: 'Talent-pool language, "always hiring", no pay range where one is expected, vague duties, and postings left open for months.' },
  { icon: 'mdi-shield-alert-outline', title: 'Scam Signals', description: 'Requests for money, equipment purchases, cheques, gift cards or crypto, chat-only interviews, free-email recruiters, and bank or ID details up front.' },
  { icon: 'mdi-comment-question-outline', title: 'Questions to Ask', description: 'Polite questions to put to the recruiter that quickly show whether a role is real and actively being filled.' },
]

const steps = [
  { title: 'Paste the posting', description: 'Copy the full job description, including any contact details and pay information.' },
  { title: 'Tell us where you found it', description: 'LinkedIn, Indeed, a recruiter message, or anywhere else — it changes which signals matter.' },
  { title: 'See both risks', description: 'Get separate ghost-job and scam risk levels, the exact phrases behind each flag, and what to ask next.' },
]

const faqs = [
  { q: 'What is a ghost job?', a: 'A ghost job is a posting for a role the company is not actively trying to fill. It may be collecting resumes for a talent pool, kept up to look like the company is growing, or left open long after the role was filled or cancelled.' },
  { q: 'How can I tell if a job posting is fake or a scam?', a: 'Common scam signs include being asked to pay for training or equipment, receiving a cheque to deposit, interviews held only over chat apps like Telegram or WhatsApp, recruiters using free email addresses, pay that seems too good for the work, and requests for bank or ID details before a formal offer.' },
  { q: 'Is a ghost job the same as a scam?', a: 'No. A ghost job usually comes from a real company that is not actively hiring for the role, so applying mostly costs you time. A scam is fraud and can cost you money or your identity. That is why the checker shows two separate risk levels.' },
  { q: 'Does a high risk result mean the job is fake?', a: 'No. The checker reports risk signals, not proof. Some legitimate postings show one or two signals, and a clean result does not guarantee a role is real. Use the results to decide what to ask before investing your time.' },
  { q: 'Is the ghost job checker free?', a: 'Yes. You can run one check per day without an account, and more with a free account.' },
]

const related = [
  { to: '/ats-resume-checker', label: 'ATS Resume Checker', icon: 'mdi-robot-outline' },
  { to: '/cover-letter-generator', label: 'Cover Letter Generator', icon: 'mdi-email-edit-outline' },
]

useSeo({ url, title, description, faqs })
</script>

<style scoped>
.check-section {
  scroll-margin-top: 72px;
}
.form-card {
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity)) !important;
}
</style>
