<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import AppIcon from '@/components/AppIcon.vue'
import EmptyState from '@/components/EmptyState.vue'
import { commentsApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { formatDate } from '@/utils/format'

const props = defineProps({
  projectId: { type: [Number, String], required: true }
})

const auth = useAuthStore()
const items = ref([])
const total = ref(0)
const page = ref(1)
const perPage = 3
const hasMore = ref(false)
const loading = ref(false)
const submitting = ref(false)
const content = ref('')
const replyTo = ref(null)
const replyContent = ref('')
const replySubmitting = ref(false)

const isLoggedIn = computed(() => auth.isLoggedIn)
const remaining = computed(() => Math.max(0, 200 - content.value.length))
const replyRemaining = computed(() => Math.max(0, 200 - replyContent.value.length))

async function load(target = 1) {
  loading.value = true
  try {
    const data = await commentsApi.list(props.projectId, { page: target, per_page: perPage })
    if (target === 1) items.value = data.items || []
    else items.value = [...items.value, ...(data.items || [])]
    total.value = data.total || 0
    page.value = data.page || target
    hasMore.value = Boolean(data.has_more)
  } catch (error) {
    if (target === 1) ElMessage.error(error.message || '留言加载失败')
  } finally {
    loading.value = false
  }
}

async function submit() {
  const text = content.value.trim()
  if (!text) {
    ElMessage.warning('请输入留言内容')
    return
  }
  if (text.length > 200) {
    ElMessage.warning('留言不能超过 200 字')
    return
  }
  submitting.value = true
  try {
    await commentsApi.create(props.projectId, text)
    content.value = ''
    ElMessage.success('留言已发表')
    await load(1)
  } catch (error) {
    ElMessage.error(error.message || '留言失败')
  } finally {
    submitting.value = false
  }
}

async function toggleLike(comment) {
  if (!isLoggedIn.value) {
    ElMessage.warning('请先登录后再点赞')
    return
  }
  try {
    const data = await commentsApi.like(comment.id)
    comment.liked = data.liked
    comment.like_count = data.like_count
    // 点赞数变化会影响排序，重载首屏
    await load(1)
  } catch (error) {
    ElMessage.error(error.message || '操作失败')
  }
}

function openReply(comment) {
  if (!isLoggedIn.value) {
    ElMessage.warning('请先登录后再追评')
    return
  }
  replyTo.value = replyTo.value?.id === comment.id ? null : comment
  replyContent.value = ''
}

async function submitReply(comment) {
  const text = replyContent.value.trim()
  if (!text) {
    ElMessage.warning('请输入追评内容')
    return
  }
  if (text.length > 200) {
    ElMessage.warning('追评不能超过 200 字')
    return
  }
  replySubmitting.value = true
  try {
    await commentsApi.reply(comment.id, text)
    replyContent.value = ''
    replyTo.value = null
    ElMessage.success('追评已发表')
    await load(1)
  } catch (error) {
    ElMessage.error(error.message || '追评失败')
  } finally {
    replySubmitting.value = false
  }
}

onMounted(() => load(1))
watch(() => props.projectId, () => load(1))
</script>

<template>
  <section class="comments-section">
    <div class="comments-head">
      <div>
        <h2><AppIcon name="comment" :size="18" /> 项目留言</h2>
        <p>按点赞数排序，默认展示前三条；追评按发表时间排列在留言下方。</p>
      </div>
      <el-tag type="info" effect="plain" round>共 {{ total }} 条</el-tag>
    </div>

    <el-card shadow="never" class="comments-card">
      <div class="comment-editor">
        <el-input
          v-model="content"
          type="textarea"
          :autosize="{ minRows: 3, maxRows: 6 }"
          maxlength="200"
          show-word-limit
          :disabled="!isLoggedIn"
          :placeholder="isLoggedIn ? '说说你的看法（1–200 字）' : '登录后可发表留言与追评'"
        />
        <div class="comment-editor__actions">
          <span class="text-muted text-sm">
            {{ isLoggedIn ? `还可输入 ${remaining} 字` : '游客仅可浏览留言' }}
          </span>
          <el-button v-if="isLoggedIn" type="primary" :loading="submitting" @click="submit">发表留言</el-button>
          <el-button v-else @click="$router.push({ path: '/login', query: { redirect: $route.fullPath } })">去登录</el-button>
        </div>
      </div>

      <el-skeleton v-if="loading && !items.length" :rows="3" animated />

      <EmptyState v-else-if="!items.length" description="还没有留言，来发表第一条吧。" />

      <ul v-else class="comment-list">
        <li v-for="comment in items" :key="comment.id" class="comment-item">
          <div class="comment-item__head">
            <span class="comment-item__avatar">{{ (comment.author?.name || '游').slice(0, 1) }}</span>
            <div class="comment-item__meta">
              <strong>{{ comment.author?.name || '匿名用户' }}</strong>
              <small>{{ formatDate(comment.created_at) }}</small>
            </div>
            <el-tag v-if="comment.author?.role && comment.author.role !== 'user'" size="small" effect="plain">
              {{ comment.author.role === 'sysadmin' ? '系统管理员' : comment.author.role === 'admin' ? '管理员' : '项目管理者' }}
            </el-tag>
          </div>

          <p class="comment-item__content">{{ comment.content }}</p>

          <div class="comment-item__actions">
            <button class="like-btn" :class="{ 'is-liked': comment.liked }" @click="toggleLike(comment)">
              <AppIcon name="like" :size="15" />
              <span>{{ comment.like_count || 0 }}</span>
            </button>
            <button class="reply-btn" @click="openReply(comment)">
              <AppIcon name="comment" :size="15" /> 追评
            </button>
          </div>

          <ul v-if="comment.replies?.length" class="reply-list">
            <li v-for="reply in comment.replies" :key="reply.id" class="reply-item">
              <span class="reply-item__name">{{ reply.author?.name || '匿名用户' }}</span>
              <span class="reply-item__content">{{ reply.content }}</span>
              <small class="reply-item__time">{{ formatDate(reply.created_at) }}</small>
            </li>
          </ul>

          <div v-if="replyTo?.id === comment.id" class="reply-editor">
            <el-input
              v-model="replyContent"
              type="textarea"
              :autosize="{ minRows: 2, maxRows: 4 }"
              maxlength="200"
              show-word-limit
              placeholder="补充说明或回应（1–200 字）"
            />
            <div class="reply-editor__actions">
              <span class="text-muted text-sm">还可输入 {{ replyRemaining }} 字</span>
              <el-button size="small" @click="replyTo = null">取消</el-button>
              <el-button size="small" type="primary" :loading="replySubmitting" @click="submitReply(comment)">
                发表追评
              </el-button>
            </div>
          </div>
        </li>
      </ul>

      <div v-if="hasMore" class="comments-more">
        <el-button :loading="loading" @click="load(page + 1)">加载更多留言</el-button>
      </div>
    </el-card>
  </section>
</template>

<style scoped>
.comments-section {
  margin-top: 36px;
}

.comments-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
}

.comments-head h2 {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 20px;
}

.comments-head p {
  margin-top: 4px;
  color: #909399;
  font-size: 13px;
}

.comment-editor {
  padding-bottom: 16px;
  border-bottom: 1px dashed #ebeef5;
}

.comment-editor__actions,
.reply-editor__actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 10px;
}

.comment-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.comment-item {
  padding: 18px 0;
  border-bottom: 1px solid #f2f3f5;
}

.comment-item:last-child {
  border-bottom: none;
}

.comment-item__head {
  display: flex;
  align-items: center;
  gap: 10px;
}

.comment-item__avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: #ecf5ff;
  color: #409eff;
  font-weight: 600;
  flex-shrink: 0;
}

.comment-item__meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.comment-item__meta strong {
  font-size: 14px;
}

.comment-item__meta small {
  color: #a8abb2;
  font-size: 12px;
}

.comment-item__content {
  margin: 10px 0 8px;
  font-size: 14px;
  line-height: 1.8;
  color: #303133;
  white-space: pre-wrap;
  word-break: break-word;
}

.comment-item__actions {
  display: flex;
  gap: 16px;
}

.like-btn,
.reply-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: none;
  background: none;
  padding: 0;
  color: #909399;
  font-size: 13px;
  cursor: pointer;
  transition: color 0.15s ease;
}

.like-btn:hover,
.reply-btn:hover {
  color: #409eff;
}

.like-btn.is-liked {
  color: #f56c6c;
}

.reply-list {
  list-style: none;
  margin: 12px 0 0;
  padding: 12px 14px;
  background: #fafafa;
  border-radius: 8px;
  display: grid;
  gap: 8px;
}

.reply-item {
  font-size: 13px;
  line-height: 1.7;
  color: #606266;
}

.reply-item__name {
  color: #409eff;
  font-weight: 600;
  margin-right: 6px;
}

.reply-item__time {
  margin-left: 8px;
  color: #c0c4cc;
  font-size: 11px;
}

.reply-editor {
  margin-top: 12px;
  padding: 12px;
  background: #f7f9fc;
  border-radius: 8px;
}

.comments-more {
  display: flex;
  justify-content: center;
  padding-top: 16px;
}
</style>