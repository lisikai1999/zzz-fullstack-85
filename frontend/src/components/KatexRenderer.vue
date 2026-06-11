<template>
  <span ref="container"></span>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import katex from 'katex'

const props = defineProps({
  latex: { type: String, default: '' },
  displayMode: { type: Boolean, default: false }
})

const container = ref(null)

function render() {
  if (!container.value || !props.latex) return
  try {
    katex.render(props.latex, container.value, {
      displayMode: props.displayMode,
      throwOnError: false,
      trust: true,
    })
  } catch (e) {
    container.value.textContent = props.latex
  }
}

onMounted(render)
watch(() => props.latex, render)
</script>
