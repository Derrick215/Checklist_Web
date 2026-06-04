<script setup lang="ts">
import { reactive, computed } from 'vue'
import { message } from 'ant-design-vue'
import { UploadOutlined } from '@ant-design/icons-vue'
import { uploadImage, imageUrl, type ChecklistItem } from '@/api'
import { sanitizeHtml } from '@/utils/sanitize'

const props = defineProps<{
  item: ChecklistItem
  categoryId: number
  chipName: string
}>()

const emit = defineEmits<{
  save: [values: Record<string, unknown>]
  cancel: []
}>()

const values = reactive<Record<string, unknown>>({
  category_id: props.categoryId,
  code: props.item.code || '',
  item_name: props.item.item_name || '',
  module: props.item.module || '',
  priority: props.item.priority || '推荐',
  item_type: props.item.item_type || '硬件',
  version: props.item.version || 'V1.0',
  detail_desc: props.item.detail_desc || '',
  pin_desc: props.item.pin_desc || '',
  reference_doc: props.item.reference_doc || '',
  item_date: props.item.item_date || '',
  images: props.item.images || [],
  sort_order: props.item.sort_order || 0,
})

function set(k: string, v: unknown) {
  values[k] = v
}

function insertImageTag(url: string) {
  const imgTag = `<img src="${url}" style="max-width:100%;margin:4px 0"/>`
  const current = String(values.detail_desc || '')
  set('detail_desc', current + imgTag + '\n')
}

async function handleDetailImageUpload(file: File) {
  try {
    const result = await uploadImage(props.chipName, file)
    insertImageTag(result.url)
    message.success('图片已上传')
  } catch {
    message.error('图片上传失败')
  }
}

async function handlePaste(e: ClipboardEvent) {
  const items = e.clipboardData?.items
  if (!items) return
  for (let i = 0; i < items.length; i++) {
    if (items[i].type.startsWith('image/')) {
      e.preventDefault()
      const file = items[i].getAsFile()
      if (file) {
        try {
          const result = await uploadImage(props.chipName, file)
          insertImageTag(result.url)
          message.success('图片已粘贴')
        } catch {
          message.error('图片粘贴失败')
        }
      }
      return
    }
  }
}

async function handleAssocImageUpload(file: File) {
  try {
    const result = await uploadImage(props.chipName, file)
    const newImages = [...(values.images as string[]), result.filename]
    set('images', newImages)
    message.success('图片已添加')
  } catch {
    message.error('图片添加失败')
  }
}

function removeAssocImage(idx: number) {
  const newImages = (values.images as string[]).filter((_, j) => j !== idx)
  set('images', newImages)
}

const detailHtml = computed(() => String(values.detail_desc || ''))

// 模板中使用的辅助函数（避免模板中写类型断言/类型注解）
function getImages(): string[] {
  return values.images as string[]
}

function onInputChange(field: string) {
  return (e: Event) => set(field, (e.target as HTMLInputElement).value)
}

function onSelectChange(field: string) {
  return (v: string) => set(field, v)
}
</script>

<template>
  <a-space direction="vertical" style="width: 100%">
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px">
      <div>编号 <a-input :value="String(values.code)" @change="onInputChange('code')" /></div>
      <div>审查项 <a-input :value="String(values.item_name)" @change="onInputChange('item_name')" /></div>
      <div>模块 <a-input :value="String(values.module)" @change="onInputChange('module')" /></div>
      <div>
        优先级
        <a-select
          :value="String(values.priority)"
          :options="[{ value: '必须', label: '必须' }, { value: '推荐', label: '推荐' }, { value: '高', label: '高' }]"
          style="width: 100%"
          @change="onSelectChange('priority')"
        />
      </div>
      <div>
        类型
        <a-select
          :value="String(values.item_type)"
          :options="[{ value: '硬件', label: '硬件' }, { value: '应用审查', label: '应用审查' }]"
          style="width: 100%"
          @change="onSelectChange('item_type')"
        />
      </div>
      <div>版本 <a-input :value="String(values.version)" @change="onInputChange('version')" /></div>
      <div>日期 <a-input :value="String(values.item_date)" @change="onInputChange('item_date')" /></div>
      <div>参考资料 <a-input :value="String(values.reference_doc)" @change="onInputChange('reference_doc')" /></div>
    </div>

    <!-- 详细说明 -->
    <div>
      <div style="margin-top: 8px; display: flex; justify-content: space-between; align-items: center">
        <span>详细说明</span>
        <a-upload
          accept="image/*"
          :show-upload-list="false"
          :before-upload="(file: any) => { handleDetailImageUpload(file); return false }"
        >
          <a-button size="small"><UploadOutlined />上传图片</a-button>
        </a-upload>
      </div>
      <a-textarea :value="detailHtml" :rows="6" @change="onInputChange('detail_desc')" @paste="handlePaste" />
      <div
        v-if="detailHtml.includes('<img')"
        style="margin-top: 4px; padding: 8px; background: #fafafa; border-radius: 4px; border: 1px dashed #d9d9d9"
      >
        <div style="font-size: 12px; color: #999; margin-bottom: 4px">图片预览:</div>
        <div v-html="sanitizeHtml(detailHtml)" />
      </div>
    </div>

    <!-- 关联图片 -->
    <div>
      <div style="margin-top: 8px; display: flex; justify-content: space-between; align-items: center">
        <span>关联图片</span>
        <a-upload
          accept="image/*"
          :show-upload-list="false"
          :before-upload="(file: any) => { handleAssocImageUpload(file); return false }"
        >
          <a-button size="small"><UploadOutlined />添加图片</a-button>
        </a-upload>
      </div>
      <div v-if="getImages().length > 0" style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 4px">
        <div
          v-for="(img, i) in getImages()"
          :key="i"
          style="position: relative; border: 1px solid #d9d9d9; border-radius: 4px; padding: 4px"
        >
          <img :src="imageUrl(chipName, img)" :alt="img" style="max-width: 120px; max-height: 80px; display: block" />
          <a-button
            size="small" danger type="link"
            style="position: absolute; top: -8px; right: -8px; padding: 0; font-size: 12px; line-height: 1"
            @click="removeAssocImage(i)"
          >x</a-button>
          <div style="font-size: 10px; color: #999; text-align: center; max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ img }}</div>
        </div>
      </div>
      <div v-else style="color: #ccc; font-size: 12px; margin-top: 4px">暂无图片</div>
    </div>

    <!-- PIN 脚说明 -->
    <div>
      <div style="margin-top: 8px">关联PIN脚说明</div>
      <a-textarea :value="String(values.pin_desc)" :rows="2" @change="onInputChange('pin_desc')" />
    </div>

    <div style="margin-top: 12px">
      <a-button type="primary" @click="emit('save', { ...values })">保存（草稿）</a-button>
      <a-button style="margin-left: 8px" @click="emit('cancel')">取消</a-button>
    </div>
  </a-space>
</template>
