-- รันไฟล์นี้ใน Supabase > SQL Editor หนึ่งครั้ง
create table products (
  id bigint generated always as identity primary key,
  name text not null,
  category text not null check (category in ('น้ำจืด','ทะเล','สวยงาม')),
  price int not null check (price > 0),
  stock int not null check (stock >= 0),
  description text not null default '',
  image_url text not null default '',
  active boolean not null default true
);

create table orders (
  id bigint generated always as identity primary key,
  customer_name text not null,
  phone text not null,
  address text not null,
  items jsonb not null,
  total int not null,
  status text not null default 'new' check (status in ('new','paid','shipped','cancelled')),
  created_at timestamptz not null default now()
);

-- เปิด RLS โดยไม่มี policy: คีย์สาธารณะอ่านหรือเขียนไม่ได้ ต้องผ่าน API เท่านั้น
alter table products enable row level security;
alter table orders enable row level security;

-- โปรเจกต์ Supabase ใหม่ต้องให้สิทธิ์ตารางแก่ API เอง (ให้เฉพาะ service_role)
grant usage on schema public to service_role;
grant select, insert, update on table public.products, public.orders to service_role;

-- สร้างออเดอร์และตัดสต็อกในธุรกรรมเดียว ราคาคิดจากฐานข้อมูล
create function create_order(p jsonb) returns orders language plpgsql as $$
declare
  it record; prod products; lines jsonb := '[]'; sum_total int := 0; result orders;
begin
  for it in
    select (x->>'product_id')::bigint as pid, sum((x->>'qty')::int)::int as qty
    from jsonb_array_elements(p->'items') x group by 1 order by 1
  loop
    select * into prod from products where id = it.pid and active for update;
    if not found then raise exception 'ไม่พบสินค้า'; end if;
    if prod.stock < it.qty then raise exception '% เหลือ % รายการ', prod.name, prod.stock; end if;
    update products set stock = stock - it.qty where id = prod.id;
    lines := lines || jsonb_build_object('product_id', prod.id, 'name', prod.name, 'price', prod.price, 'qty', it.qty);
    sum_total := sum_total + prod.price * it.qty;
  end loop;
  insert into orders (customer_name, phone, address, items, total)
  values (p->>'customer_name', p->>'phone', p->>'address', lines, sum_total)
  returning * into result;
  return result;
end $$;

create function set_order_status(p_id bigint, p_status text) returns orders language plpgsql as $$
declare o orders; x jsonb;
begin
  select * into o from orders where id = p_id for update;
  if not found then raise exception 'ไม่พบคำสั่งซื้อ'; end if;
  if o.status = 'cancelled' then raise exception 'คำสั่งซื้อนี้ยกเลิกแล้ว'; end if;
  if p_status = 'cancelled' then
    for x in select * from jsonb_array_elements(o.items) loop
      update products set stock = stock + (x->>'qty')::int where id = (x->>'product_id')::bigint;
    end loop;
  end if;
  update orders set status = p_status where id = p_id returning * into o;
  return o;
end $$;

revoke execute on function create_order(jsonb), set_order_status(bigint, text) from public, anon, authenticated;
grant execute on function create_order(jsonb), set_order_status(bigint, text) to service_role;

insert into storage.buckets (id, name, public) values ('fish', 'fish', true) on conflict do nothing;

insert into products (name, category, price, stock, description) values
  ('ปลานิลสด','น้ำจืด',90,40,'ตัวละประมาณ 600–800 กรัม'),
  ('ปลาทับทิม','น้ำจืด',130,25,'เนื้อแน่น เหมาะกับนึ่งและเผา'),
  ('ปลากะพงขาว','ทะเล',220,18,'ตัวละประมาณ 800 กรัม'),
  ('ปลาทูสด','ทะเล',80,50,'ขายเป็นแพ็ก 500 กรัม'),
  ('ปลากัดฮาล์ฟมูน','สวยงาม',150,12,'คละสี ตัวผู้'),
  ('ปลาทองออรันดา','สวยงาม',120,15,'ขนาด 2–3 นิ้ว');
