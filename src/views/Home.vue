<script setup lang="ts">
import FishArt from '../components/FishArt.vue'
</script>

<template>
  <section class="hero">
    <div>
      <h1>ปลาหลากชนิด ครบในร้านเดียว</h1>
      <p>ปลาน้ำจืด ปลาทะเล และปลาสวยงาม เลือกใส่ตะกร้าแล้วสั่งได้เลย</p>
      <RouterLink to="/products" class="btn">ดูปลาทั้งหมด</RouterLink>
    </div>
    <FishArt category="สวยงาม" />
  </section>
  <h2 style="margin-top: 32px">เกี่ยวกับร้าน</h2>
  <p>เราคัดปลาใหม่ทุกวัน แจ้งน้ำหนักและขนาดชัดเจน ปลาสวยงามบรรจุถุงออกซิเจนก่อนส่ง</p>
</template>
