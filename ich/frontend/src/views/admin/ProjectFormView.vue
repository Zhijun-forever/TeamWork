<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import AppIcon from '@/components/AppIcon.vue'
import EmptyState from '@/components/EmptyState.vue'
import { mapApi, projectsApi, taxonomyApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { LEVEL_OPTIONS } from '@/utils/constants'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const isEdit = computed(() => route.name === 'project-edit')
const projectId = computed(() => Number(route.params.id || 0))
const isAdmin = computed(() => ['sysadmin', 'admin'].includes(auth.role))

const formRef = ref()
const loading = ref(true)
const saving = ref(false)
const loadError = ref('')
const existing = ref(null)
const regions = ref([])
const categories = ref([])
const tagOptions = ref([])
const coverFile = ref(null)
const coverPreview = ref('')
const activeTab = ref('basic')
const locating = ref(false)

/** 地址 → 经纬度（腾讯地图 WebService 代理，key 不出后端） */
async function locateAddress() {
  const address = (form.location_address || '').trim()
  if (!address) {
    ElMessage.warning('请先填写地点描述')
    return
  }
  locating.value = true
  try {
    const data = await mapApi.geocode(address)
    form.location_lng = data.lng
    form.location_lat = data.lat
    ElMessage.success(`已定位：${Number(data.lng).toFixed(4)}, ${Number(data.lat).toFixed(4)}`)
  } catch (error) {
    ElMessage.error(error.message || '地址解析失败，可手动填写经纬度')
  } finally {
    locating.value = false
  }
}

function clearLocation() {
  form.location_address = ''
  form.location_lng = ''
  form.location_lat = ''
}

/** 演示快捷：填入默认坐标（北京天安门广场），留空时详情页也会回落到这里 */
function useDefaultLocation() {
  form.location_address = '北京天安门广场'
  form.location_lng = 116.39742
  form.location_lat = 39.909
  ElMessage.success('已填入默认位置：北京天安门广场')
}

const form = reactive({
  title: '',
  summary: '',
  region_id: '',
  category_id: '',
  level: '国家级',
  tags: [],
  content: '',
  history: '',
  inheritance: '',
  protection: '',
  protection_unit: '',
  source_url: '',
  visibility: 'public',
  location_address: '',
  location_lng: '',
  location_lat: ''
})

const rules = {
  title: [
    { required: true, message: '请输入项目名称', trigger: 'blur' },
    { max: 100, message: '项目名称不超过 100 字', trigger: 'blur' }
  ],
  summary: [
    { required: true, message: '请输入摘要', trigger: 'blur' },
    { max: 300, message: '摘要不超过 300 字', trigger: 'blur' }
  ],
  region_id: [{ required: true, message: '请选择所属地区', trigger: 'change' }],
  category_id: [{ required: true, message: '请选择门类', trigger: 'change' }]
}

async function loadOptions() {
  try {
    const data = await taxonomyApi.options()
    regions.value = data.regions || []
    categories.value = data.categories || []
    tagOptions.value = (data.tags || []).map((item) => item.name)
  } catch (error) {
    ElMessage.error(error.message || '分类数据加载失败')
  }
}

function matchRegionId(name) {
  return regions.value.find((item) => String(name || '').includes(item.name))?.id || ''
}

function matchCategoryId(name) {
  return categories.value.find((item) => item.name === name)?.id || ''
}

async function loadProject() {
  if (!isEdit.value) return
  try {
    const data = await projectsApi.get(projectId.value)
    existing.value = data
    const project = data.project || {}
    if (data.permissions && data.permissions.can_edit === false) {
      loadError.value = '你没有编辑该项目的权限，或项目已归档只读。'
      return
    }
    Object.assign(form, {
      title: project.title || '',
      summary: project.summary || '',
      region_id: matchRegionId(project.region || project.province),
      category_id: matchCategoryId(project.category),
      level: project.level || '国家级',
      tags: project.tags || [],
      content: data.detail?.content || project.description || '',
      history: data.detail?.history || '',
      inheritance: data.detail?.inheritance || '',
      protection: data.detail?.protection || '',
      protection_unit: project.protection_unit || '',
      source_url: project.source_url || data.detail?.source_url || '',
      visibility: project.visibility || 'public',
      location_address: project.location_address || data.location?.address || '',
      location_lng: project.location_lng ?? data.location?.lng ?? '',
      location_lat: project.location_lat ?? data.location?.lat ?? ''
    })
    if (project.cover) coverPreview.value = project.cover
  } catch (error) {
    loadError.value = error.message || '项目加载失败'
  }
}

function handleFileChange(uploadFile) {
  const file = uploadFile.raw
  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    ElMessage.warning('封面仅支持 JPG / PNG / WebP')
    return
  }
  if (file.size > 10 * 1024 * 1024) {
    ElMessage.warning('封面文件不能超过 10MB')
    return
  }
  coverFile.value = file
  coverPreview.value = URL.createObjectURL(file)
}

function buildFormData(publish) {
  const data = new FormData()
  data.append('title', form.title.trim())
  data.append('summary', form.summary.trim())
  data.append('region_id', form.region_id)
  data.append('category_id', form.category_id)
  data.append('level', form.level)
  form.tags.forEach((tag) => data.append('tags', tag))
  data.append('content', form.content)
  data.append('history', form.history)
  data.append('inheritance', form.inheritance)
  data.append('protection', form.protection)
  data.append('protection_unit', form.protection_unit)
  data.append('source_url', form.source_url)
  data.append('visibility', form.visibility)
  data.append('location_address', (form.location_address || '').trim())
  data.append('location_lng', form.location_lng === '' ? '' : String(form.location_lng))
  data.append('location_lat', form.location_lat === '' ? '' : String(form.location_lat))
  if (publish) data.append('publish', '1')
  if (coverFile.value) data.append('cover', coverFile.value)
  return data
}

async function save(mode) {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) {
    activeTab.value = 'basic'
    return
  }
  if (existing.value && existing.value.permissions?.can_edit === false) {
    ElMessage.warning('当前项目不可编辑')
    return
  }
  if (isEdit.value && existing.value?.project?.status === 'archived') {
    ElMessage.warning('归档项目只读，请先在归档管理中恢复或提交修改申请')
    return
  }

  saving.value = true
  try {
    const payload = buildFormData(mode === 'publish')
    let response
    if (isEdit.value) response = await projectsApi.update(projectId.value, payload)
    else response = await projectsApi.create(payload)

    const pid = isEdit.value ? projectId.value : response?.project?.id
    if (mode === 'submit' && pid) {
      await projectsApi.status(pid, 'submit')
    }
    ElMessage.success(
      mode === 'submit' ? '已提交审核，等待管理员处理' : mode === 'publish' ? '项目已发布' : '已保存'
    )
    router.push('/admin/projects')
  } catch (error) {
    ElMessage.error(error.message || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await loadOptions()
  await loadProject()
  loading.value = false
})
</script>

<template>
  <div>
    <PageHeader
      :title="isEdit ? '编辑项目' : '新建项目'"
      :description="isEdit ? '修改项目资料、重新提交审核或保存草稿。' : '填写项目基本资料，带 * 为必填项；保存后按状态流转提交审核。'"
    >
      <template #actions>
        <el-button @click="router.push('/admin/projects')">返回项目库</el-button>
      </template>
    </PageHeader>

    <el-skeleton v-if="loading" :rows="12" animated />

    <EmptyState v-else-if="loadError" :description="loadError">
      <el-button type="primary" @click="router.push('/admin/projects')">返回项目库</el-button>
    </EmptyState>

    <div v-else class="form-layout">
      <el-card class="form-main" shadow="never">
        <div v-if="existing?.project" class="form-status">
          <span>当前状态</span>
          <StatusTag :status="existing.project.status" />
          <span class="text-muted text-sm">项目 ID {{ existing.project.id }}</span>
        </div>

        <el-tabs v-model="activeTab">
          <el-tab-pane label="基本信息" name="basic">
            <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
              <el-form-item label="项目名称" prop="title">
                <el-input v-model="form.title" maxlength="100" show-word-limit placeholder="例如：苗族刺绣" />
              </el-form-item>

              <div class="form-grid">
                <el-form-item label="所属地区（省）" prop="region_id">
                  <el-select v-model="form.region_id" placeholder="请选择省份" filterable>
                    <el-option v-for="item in regions" :key="item.id" :label="item.name" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="门类" prop="category_id">
                  <el-select v-model="form.category_id" placeholder="请选择门类">
                    <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="名录级别">
                  <el-select v-model="form.level">
                    <el-option v-for="item in LEVEL_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
                  </el-select>
                </el-form-item>
                <el-form-item label="可见范围">
                  <el-radio-group v-model="form.visibility">
                    <el-radio-button value="public">公开</el-radio-button>
                    <el-radio-button value="internal">不公开</el-radio-button>
                  </el-radio-group>
                </el-form-item>
              </div>

              <el-form-item label="标签">
                <el-select
                  v-model="form.tags"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  placeholder="输入标签后回车添加，最多 8 个"
                  :multiple-limit="8"
                >
                  <el-option v-for="tag in tagOptions" :key="tag" :label="tag" :value="tag" />
                </el-select>
              </el-form-item>

              <el-form-item label="摘要" prop="summary">
                <el-input
                  v-model="form.summary"
                  type="textarea"
                  :autosize="{ minRows: 3, maxRows: 5 }"
                  maxlength="300"
                  show-word-limit
                  placeholder="用 80–150 字说明项目是什么、在哪里、有什么特点"
                />
              </el-form-item>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="详细资料" name="detail">
            <el-form label-position="top">
              <el-form-item label="基本内容 / 技艺流程">
                <el-input v-model="form.content" type="textarea" :autosize="{ minRows: 5, maxRows: 10 }" placeholder="核心技艺、典型纹样、代表作品、相关习俗等" />
              </el-form-item>
              <el-form-item label="历史渊源">
                <el-input v-model="form.history" type="textarea" :autosize="{ minRows: 4, maxRows: 8 }" placeholder="项目的历史脉络、传承谱系、重要节点" />
              </el-form-item>
              <el-form-item label="传承谱系">
                <el-input v-model="form.inheritance" type="textarea" :autosize="{ minRows: 3, maxRows: 6 }" placeholder="代表性传承人、传习活动与谱系资料" />
              </el-form-item>
              <el-form-item label="保护措施">
                <el-input v-model="form.protection" type="textarea" :autosize="{ minRows: 4, maxRows: 8 }" placeholder="记录性保护、生产性保护、展示传播等" />
              </el-form-item>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="封面与来源" name="media">
            <el-form label-position="top">
              <el-form-item label="封面图片">
                <div class="cover-upload">
                  <div class="cover-upload__preview">
                    <el-image v-if="coverPreview" :src="coverPreview" fit="cover" />
                    <div v-else class="cover-upload__empty"><AppIcon name="picture" :size="28" /><span>暂无封面</span></div>
                  </div>
                  <div class="cover-upload__body">
                    <el-upload
                      action="#"
                      :auto-upload="false"
                      :show-file-list="false"
                      accept="image/jpeg,image/png,image/webp"
                      :on-change="handleFileChange"
                    >
                      <el-button>选择图片</el-button>
                    </el-upload>
                    <p class="muted-note">JPG / PNG / WebP，单文件 ≤ 10MB；后端会生成 400px 缩略图。</p>
                  </div>
                </div>
              </el-form-item>
              <div class="form-grid">
                <el-form-item label="保护单位">
                  <el-input v-model="form.protection_unit" placeholder="例如：黔东南州非遗保护中心" />
                </el-form-item>
                <el-form-item label="资料来源链接">
                  <el-input v-model="form.source_url" placeholder="公开名录、公开报道或授权资料 URL" />
                </el-form-item>
              </div>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="项目位置（可选）" name="location">
            <el-form label-position="top">
              <el-form-item label="地点描述">
                <el-input
                  v-model="form.location_address"
                  maxlength="200"
                  show-word-limit
                  placeholder="例如：贵州省黔东南苗族侗族自治州雷山县西江镇"
                />
              </el-form-item>
              <p class="muted-note location-hint">
                位置为非必填字段：留空时详情页地图默认定位到「北京天安门广场」并标注“默认位置”，
                填写地址后可点「按地址定位」获取真实经纬度。
              </p>
              <div class="form-grid">
                <el-form-item label="经度（lng）">
                  <el-input v-model="form.location_lng" placeholder="例如 108.07" />
                </el-form-item>
                <el-form-item label="纬度（lat）">
                  <el-input v-model="form.location_lat" placeholder="例如 26.38" />
                </el-form-item>
                <el-form-item label="地图定位">
                  <div class="location-actions">
                    <el-button :loading="locating" @click="locateAddress">按地址定位</el-button>
                    <el-button @click="useDefaultLocation">使用默认位置</el-button>
                    <el-button @click="clearLocation">清除位置</el-button>
                  </div>
                </el-form-item>
              </div>
            </el-form>
          </el-tab-pane>
        </el-tabs>

        <div class="form-actions">
          <el-button @click="router.push('/admin/projects')">取消</el-button>
          <el-button v-if="isEdit" :loading="saving" @click="save('draft')">
            {{ isAdmin ? '保存修改' : '保存' }}
          </el-button>
          <template v-else>
            <el-button :loading="saving" @click="save('draft')">保存草稿</el-button>
            <el-button v-if="isAdmin" type="primary" :loading="saving" @click="save('publish')">
              保存并发布
            </el-button>
            <el-button v-else type="primary" :loading="saving" @click="save('submit')">
              提交审核
            </el-button>
          </template>
          <el-button
            v-if="isEdit && !isAdmin && ['draft', 'rejected'].includes(existing?.project?.status)"
            type="primary"
            :loading="saving"
            @click="save('submit')"
          >
            重新提交审核
          </el-button>
        </div>
      </el-card>

      <aside class="form-side">
        <el-card shadow="never">
          <div class="side-title">填写提示</div>
          <ul class="side-list">
            <li>项目名称使用公开名录中的规范名称。</li>
            <li>摘要会出现在列表卡片与 AI 检索片段中。</li>
            <li>地区与门类使用数据库 ID，不在前端存中文枚举。</li>
            <li>项目管理者保存后需提交审核；管理员可直接发布。</li>
            <li>归档项目只读，需先恢复或提交修改申请。</li>
          </ul>
        </el-card>
        <el-card shadow="never">
          <div class="side-title">状态流转</div>
          <div class="flow">
            <span>草稿</span><AppIcon name="arrowRight" :size="14" /><span>待审核</span><AppIcon name="arrowRight" :size="14" /><span>发布</span>
          </div>
          <p class="muted-note mt-8">驳回后可修改并重新提交；已发布项目可归档，归档后只读。</p>
        </el-card>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.form-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 16px;
  align-items: start;
}

.form-status {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-bottom: 14px;
  margin-bottom: 4px;
  border-bottom: 1px solid #f2f3f5;
  color: #606266;
  font-size: 13px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 18px;
  border-top: 1px solid #f2f3f5;
}

.form-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.side-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 10px;
}

.side-list {
  margin: 0;
  padding-left: 18px;
  color: #606266;
  font-size: 13px;
  line-height: 1.9;
}

.flow {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  color: #409eff;
  font-size: 12px;
}

.flow span {
  padding: 3px 8px;
  border-radius: 999px;
  background: #ecf5ff;
}

.cover-upload {
  display: flex;
  gap: 18px;
  align-items: flex-start;
}

.cover-upload__preview {
  width: 220px;
  aspect-ratio: 16 / 10;
  border: 1px dashed #dcdfe6;
  border-radius: 8px;
  overflow: hidden;
  background: #fafafa;
}

.cover-upload__preview :deep(.el-image) {
  width: 100%;
  height: 100%;
}

.cover-upload__empty {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: #a8abb2;
  font-size: 12px;
}

.cover-upload__body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

@media (max-width: 1080px) {
  .form-layout {
    grid-template-columns: 1fr;
  }

  .form-side {
    display: grid;
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 620px) {
  .form-grid,
  .form-side {
    grid-template-columns: 1fr;
  }

  .cover-upload {
    flex-direction: column;
  }

  .cover-upload__preview {
    width: 100%;
  }

  .form-actions {
    flex-wrap: wrap;
  }
}
</style>