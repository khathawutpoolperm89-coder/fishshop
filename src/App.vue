<script setup lang="ts">
import { count } from './cart'
</script>

<template>
  <header>
    <div class="wrap bar">
      <RouterLink to="/" class="logo">ตลาดปลาคุณน้ำ</RouterLink>
      <nav>
        <RouterLink to="/">หน้าแรก</RouterLink>
        <RouterLink to="/products">สินค้า</RouterLink>
        <RouterLink to="/cart">ตะกร้า ({{ count }})</RouterLink>
        <RouterLink to="/contact">ติดต่อเรา</RouterLink>
        <RouterLink to="/shop">ร้านค้า</RouterLink>
      </nav>
    </div>
  </header>
  <main class="wrap"><RouterView /></main>
  <footer>ตลาดปลาคุณน้ำ · ปลาสดและปลาสวยงาม</footer>
</template>
