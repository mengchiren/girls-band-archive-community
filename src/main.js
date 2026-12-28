import { createApp } from 'vue'
import App from './App.vue'
import './style.css'
import './scenes.css'
import './media.css'
import './home.css'
import './community.css'

if (!Object.groupBy) Object.groupBy = (items,key) => Array.from(items).reduce((groups,x,i)=>{
  const group = key(x,i)
  groups[group] ??= []
  groups[group].push(x)
  return groups
},Object.create(null))
createApp(App).mount('#app')
