<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from '@/components/AppIcon.vue'
import { aiApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { AI_MODE_LABELS } from '@/utils/constants'

const router = useRouter()
const auth = useAuthStore()

const messages = ref([])
const question = ref('')
const sending = ref(false)
const remaining = ref(null)
const limit = ref(15)
const chatBody = ref(null)
const quotaLoading = ref(false)

const suggestions = [
  '贵州有哪些传统音乐类项目？',
  '苗族刺绣和侗族大歌有什么区别？',
  '推荐 3 个传统戏剧类项目',
  '传统技艺类项目主要分布在哪些地区？'
]

const loggedIn = computed(() => auth.isLoggedIn)

async function loadQuota() {
  if (!loggedIn.value) return
  quotaLoading.value = true
  try {
    const data = await aiApi.quota()
    remaining.value = data.remaining
    limit.value = data.limit || 15
  } catch {
    remaining.value = null
  } finally {
    quotaLoading.value = false
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (chatBody.value) chatBody.value.scrollTop = chatBody.value.scrollHeight
  })
}

function useSuggestion(text) {
  question.value = text
  send()
}

async function send() {
  const text = question.value.trim()
  if (!text || sending.value) return
  if (!loggedIn.value) {
    router.push({ name: 'login', query: { redirect: '/ai' } })
    return
  }
  if (remaining.value !== null && remaining.value <= 0) {
    ElMessage.warning('今日提问次数已用完，请明天再试')
    return
  }

  messages.value.push({ role: 'user', content: text })
  question.value = ''
  sending.value = true
  scrollToBottom()

  try {
    const data = await aiApi.chat(text)
    messages.value.push({
      role: 'assistant',
      content: data.answer,
      sources: data.sources || [],
      mode: data.mode,
      modeLabel: AI_MODE_LABELS[data.mode] || data.mode
    })
    remaining.value = data.remaining
  } catch (error) {
    if (error.status === 401) {
      router.push({ name: 'login', query: { redirect: '/ai' } })
      return
    }
    ElMessage.error(error.message || '问答服务暂不可用，请稍后重试')
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

function openSource(source) {
  if (source.project_id) router.push(`/projects/${source.project_id}`)
}

onMounted(() => {
  if (auth.isLoggedIn) loadQuota()
  else auth.fetchMe().then(() => loadQuota())
})
</script>

<template>
  <div class="ai-page">
    <div class="container ai-layout">
      <section class="ai-main">
        <div class="ai-head">
          <div>
            <span class="ai-badge"><AppIcon name="magic" :size="15" /> AI 知识问答</span>
            <h1>向非遗知识库提问</h1>
            <p>基于平台公开项目资料回答，提问次数每人每天 15 次，回答附带引用来源。</p>
          </div>
          <div v-if="loggedIn" class="ai-quota">
            <span>今日剩余</span>
            <strong>{{ remaining ?? '—' }}</strong>
            <span>/ {{ limit }} 次</span>
          </div>
        </div>

        <el-card class="chat-card" shadow="never">
          <div ref="chatBody" class="chat-body">
            <div v-if="!messages.length" class="chat-welcome">
              <div class="chat-welcome__icon"><AppIcon name="magic" :size="30" /></div>
              <h2>{{ loggedIn ? '你好，想了解哪一项非遗？' : '登录后即可使用 AI 问答' }}</h2>
              <p v-if="loggedIn">可以问地区、门类、项目对比、代表性项目等问题。</p>
              <p v-else>AI 问答仅对登录用户开放，登录后可获得每日 15 次提问额度。</p>
              <el-button v-if="!loggedIn" type="primary" @click="router.push({ name: 'login', query: { redirect: '/ai' } })">
                去登录
              </el-button>
            </div>

            <div v-for="(message, index) in messages" :key="index" class="chat-message" :class="`chat-message--${message.role}`">
              <el-avatar :size="34" class="chat-avatar" :class="{ 'chat-avatar--ai': message.role === 'assistant' }">
                <AppIcon v-if="message.role === 'assistant'" name="magic" :size="17" />
                <template v-else>{{ auth.displayName.slice(0, 1) }}</template>
              </el-avatar>
              <div class="chat-content">
                <div class="chat-bubble">
                  <p v-for="(line, lineIndex) in String(message.content).split(/\n+/) " :key="lineIndex">{{ line }}</p>
                </div>
                <div v-if="message.role === 'assistant'" class="chat-meta">
                  <el-tag size="small" type="info" effect="plain">{{ message.modeLabel }}</el-tag>
                  <span>回答仅供参考</span>
                </div>
                <div v-if="message.sources?.length" class="chat-sources">
                  <div class="chat-sources__title"><AppIcon name="link" :size="14" /> 引用来源（{{ message.sources.length }}）</div>
                  <button
                    v-for="(source, sourceIndex) in message.sources"
                    :key="sourceIndex"
                    type="button"
                    class="chat-source"
                    @click="openSource(source)"
                  >
                    <span>{{ sourceIndex + 1 }}</span>
                    <strong>{{ source.title }}</strong>
                    <small>{{ source.category }}</small>
                  </button>
                </div>
              </div>
            </div>

            <div v-if="sending" class="chat-message chat-message--assistant">
              <el-avatar :size="34" class="chat-avatar chat-avatar--ai"><AppIcon name="magic" :size="17" /></el-avatar>
              <div class="chat-content">
                <div class="chat-bubble chat-bubble--typing"><span></span><span></span><span></span> 正在检索公开资料…</div>
              </div>
            </div>
          </div>

          <div class="chat-composer">
            <el-input
              v-model="question"
              type="textarea"
              :autosize="{ minRows: 2, maxRows: 5 }"
              placeholder="输入与非遗项目相关的问题，Enter 发送，Shift + Enter 换行"
              :disabled="!loggedIn || sending"
              @keydown.enter.exact.prevent="send"
            />
            <div class="chat-composer__foot">
              <span class="muted-note">仅回答平台公开项目相关问题，不提供天气、新闻等超出范围的内容。</span>
              <el-button type="primary" :loading="sending" :disabled="!loggedIn" @click="send">
                <AppIcon name="promotion" :size="16" /> 发送
              </el-button>
            </div>
          </div>
        </el-card>

        <div class="suggestions">
          <span>试试这样问：</span>
          <button v-for="item in suggestions" :key="item" type="button" @click="useSuggestion(item)">
            {{ item }}
          </button>
        </div>
      </section>

      <aside class="ai-side">
        <el-card shadow="never">
          <div class="side-title"><AppIcon name="shield" :size="16" /> 回答边界</div>
          <ul class="boundary-list">
            <li>只使用平台已发布的公开项目资料。</li>
            <li>每条回答附引用项目，可点击核对。</li>
            <li>资料不足时会明确说明，不编造结论。</li>
            <li>不回答与非遗无关的问题。</li>
          </ul>
        </el-card>
        <el-card shadow="never">
          <div class="side-title"><AppIcon name="chart" :size="16" /> 本次会话</div>
          <div class="session-stat">
            <span>提问次数</span>
            <strong>{{ messages.filter((item) => item.role === 'user').length }}</strong>
          </div>
          <div class="session-stat">
            <span>剩余额度</span>
            <strong>{{ remaining ?? '—' }} / {{ limit }}</strong>
          </div>
          <el-button class="mt-16" plain @click="router.push('/projects')">去项目库浏览</el-button>
        </el-card>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.ai-page {
  padding: 32px 0 48px;
  background:
    radial-gradient(circle at 88% 0%, rgba(64, 158, 255, 0.1), transparent 28%),
    #f8fafc;
}

.ai-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 20px;
  align-items: start;
}

.ai-head {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  align-items: flex-end;
  margin-bottom: 18px;
}

.ai-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #337ecc;
  background: #ecf5ff;
  border-radius: 999px;
  padding: 4px 10px;
  font-size: 12px;
}

.ai-head h1 {
  margin-top: 10px;
  font-size: 30px;
  letter-spacing: -0.6px;
}

.ai-head p {
  margin-top: 6px;
  color: #909399;
  font-size: 13px;
}

.ai-quota {
  display: flex;
  align-items: baseline;
  gap: 5px;
  color: #909399;
  font-size: 12px;
  white-space: nowrap;
}

.ai-quota strong {
  font-size: 26px;
  color: #409eff;
}

.chat-card :deep(.el-card__body) {
  padding: 0;
}

.chat-body {
  height: min(58vh, 560px);
  min-height: 360px;
  overflow-y: auto;
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.chat-welcome {
  margin: auto;
  text-align: center;
  max-width: 480px;
  padding: 20px;
}

.chat-welcome__icon {
  width: 62px;
  height: 62px;
  margin: 0 auto 14px;
  border-radius: 18px;
  background: #ecf5ff;
  color: #409eff;
  display: grid;
  place-items: center;
}

.chat-welcome h2 {
  font-size: 20px;
}

.chat-welcome p {
  margin: 8px 0 16px;
  color: #909399;
  font-size: 13px;
  line-height: 1.7;
}

.chat-message {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.chat-message--user {
  flex-direction: row-reverse;
}

.chat-avatar {
  background: #409eff;
  flex-shrink: 0;
  font-size: 13px;
}

.chat-avatar--ai {
  background: linear-gradient(135deg, #337ecc, #409eff);
}

.chat-content {
  max-width: min(78%, 720px);
}

.chat-message--user .chat-content {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

.chat-bubble {
  background: #f5f7fa;
  border-radius: 2px 12px 12px 12px;
  padding: 11px 14px;
  color: #303133;
  font-size: 14px;
  line-height: 1.8;
}

.chat-message--user .chat-bubble {
  background: #409eff;
  color: #fff;
  border-radius: 12px 2px 12px 12px;
}

.chat-bubble p + p {
  margin-top: 6px;
}

.chat-bubble--typing {
  color: #909399;
}

.chat-bubble--typing span {
  display: inline-block;
  width: 5px;
  height: 5px;
  margin-right: 3px;
  border-radius: 50%;
  background: #a8abb2;
  animation: blink 1.1s infinite;
}

.chat-bubble--typing span:nth-child(2) {
  animation-delay: 0.15s;
}

.chat-bubble--typing span:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes blink {
  0%,
  80%,
  100% {
    opacity: 0.25;
  }
  40% {
    opacity: 1;
  }
}

.chat-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  color: #a8abb2;
  font-size: 11px;
}

.chat-sources {
  margin-top: 10px;
  padding: 10px 12px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fafcff;
}

.chat-sources__title {
  display: flex;
  align-items: center;
  gap: 5px;
  color: #606266;
  font-size: 12px;
  margin-bottom: 6px;
}

.chat-source {
  width: 100%;
  border: 0;
  background: transparent;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  text-align: left;
  cursor: pointer;
  color: #303133;
}

.chat-source:hover strong {
  color: #409eff;
}

.chat-source > span {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #ecf5ff;
  color: #337ecc;
  font-size: 11px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}

.chat-source strong {
  font-size: 12px;
  font-weight: 500;
}

.chat-source small {
  color: #a8abb2;
  font-size: 11px;
}

.chat-composer {
  border-top: 1px solid #ebeef5;
  padding: 14px 18px 16px;
}

.chat-composer__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
}

.suggestions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 14px;
  color: #909399;
  font-size: 12px;
}

.suggestions button {
  border: 1px solid #dcdfe6;
  background: #fff;
  color: #606266;
  padding: 5px 10px;
  border-radius: 999px;
  font-size: 12px;
  cursor: pointer;
}

.suggestions button:hover {
  border-color: #409eff;
  color: #409eff;
}

.ai-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.side-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 10px;
}

.boundary-list {
  margin: 0;
  padding-left: 18px;
  color: #606266;
  font-size: 13px;
  line-height: 1.9;
}

.session-stat {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px dashed #f2f3f5;
  color: #909399;
  font-size: 13px;
}

.session-stat strong {
  color: #303133;
}

@media (max-width: 1080px) {
  .ai-layout {
    grid-template-columns: 1fr;
  }

  .ai-side {
    display: grid;
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 620px) {
  .ai-head {
    flex-direction: column;
    align-items: flex-start;
  }

  .chat-body {
    height: 50vh;
    padding: 16px;
  }

  .chat-content {
    max-width: 84%;
  }

  .chat-composer__foot {
    align-items: flex-end;
    flex-direction: column;
  }

  .ai-side {
    grid-template-columns: 1fr;
  }
}
</style>