<template>
  <div class="video-player">
    <video 
      v-if="videoSrc" 
      :src="videoSrc" 
      :controls="controls"
      :autoplay="autoplay"
      :loop="loop"
      :muted="muted"
      :width="width"
      :height="height"
      @play="onPlay"
      @pause="onPause"
      @ended="onEnded"
      @timeupdate="onTimeUpdate"
      @loadedmetadata="onLoadedMetadata"
      class="video-element"
    ></video>
    <div v-else class="placeholder">
      <p>{{ $t('videoplayer.noSource') }}</p>
    </div>
    
    <div v-if="showControls" class="player-controls">
      <button @click="togglePlayback" class="control-btn">
        {{ isPlaying ? '⏸️' : '▶️' }}
      </button>
      <input 
        type="range" 
        class="seek-bar" 
        :min="0" 
        :max="duration" 
        :value="currentTime" 
        @input="onSeek"
      />
      <span class="time-display">{{ formatTime(currentTime) }} / {{ formatTime(duration) }}</span>
    </div>
  </div>
</template>

<script>
export default {
  name: 'VideoPlayer',
  props: {
    videoSrc: {
      type: String,
      default: null
    },
    controls: {
      type: Boolean,
      default: true
    },
    autoplay: {
      type: Boolean,
      default: false
    },
    loop: {
      type: Boolean,
      default: false
    },
    muted: {
      type: Boolean,
      default: false
    },
    width: {
      type: [String, Number],
      default: '100%'
    },
    height: {
      type: [String, Number],
      default: 'auto'
    },
    showControls: {
      type: Boolean,
      default: false
    }
  },
  data() {
    return {
      isPlaying: false,
      currentTime: 0,
      duration: 0
    }
  },
  methods: {
    togglePlayback() {
      const video = this.$el.querySelector('video')
      if (this.isPlaying) {
        video.pause()
      } else {
        video.play()
      }
    },
    onPlay() {
      this.isPlaying = true
      this.$emit('play')
    },
    onPause() {
      this.isPlaying = false
      this.$emit('pause')
    },
    onEnded() {
      this.isPlaying = false
      this.$emit('ended')
    },
    onTimeUpdate(event) {
      this.currentTime = event.target.currentTime
      this.$emit('timeupdate', event.target.currentTime)
    },
    onLoadedMetadata(event) {
      this.duration = event.target.duration
      this.$emit('loadedmetadata', event.target.duration)
    },
    onSeek(event) {
      const video = this.$el.querySelector('video')
      video.currentTime = event.target.value
      this.currentTime = event.target.value
      this.$emit('seek', event.target.value)
    },
    formatTime(seconds) {
      const mins = Math.floor(seconds / 60)
      const secs = Math.floor(seconds % 60)
      return `${mins}:${secs < 10 ? '0' : ''}${secs}`
    }
  }
}
</script>

<style scoped>
.video-player {
  position: relative;
  display: inline-block;
}

.video-element {
  width: 100%;
  height: auto;
  max-width: 100%;
}

.placeholder {
  width: 100%;
  height: 200px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f0f0f0;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.player-controls {
  display: flex;
  align-items: center;
  margin-top: 10px;
  padding: 10px;
  background-color: #f5f5f5;
  border-radius: 4px;
}

.control-btn {
  background: none;
  border: none;
  font-size: 1.5em;
  cursor: pointer;
  margin-right: 10px;
  padding: 5px;
}

.seek-bar {
  flex-grow: 1;
  margin-right: 10px;
}

.time-display {
  font-family: monospace;
  font-size: 14px;
  min-width: 80px;
  text-align: right;
}
</style>