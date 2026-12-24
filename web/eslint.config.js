import { withVueTs, vueTsConfigs } from '@vue/eslint-config-typescript'
import vue from 'eslint-plugin-vue'

export default withVueTs(
  { ignores: ['dist/**', 'coverage/**', '.vite/**'] },
  vue.configs['flat/essential'],
  vueTsConfigs.recommended,
)
