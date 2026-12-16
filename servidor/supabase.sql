-- Canelita: tabla de perfiles. Pégalo en Supabase → SQL Editor → New query → Run. Se puede ejecutar más de una vez.
-- Cada usuario tiene una fila con sus rangos y su fuente. Las políticas (RLS) hacen que cada uno
-- solo pueda leer y cambiar la suya: ni otros usuarios ni la clave pública ven las de los demás.
-- Nunca se guardan contraseñas del sensor ni tokens: solo el tipo de sensor, el usuario de seguidor y la dirección de Nightscout.

create table if not exists public.perfiles (
  id          uuid primary key references auth.users (id) on delete cascade,
  rangos      jsonb,
  fuente      jsonb,
  actualizado timestamptz not null default now()
);

-- Energía, cariño y ropa de cada mascota del usuario: { leon: { e, c, t, ropa: { cabeza, cara, cuello } }, … }
alter table public.perfiles add column if not exists cuidados jsonb;

alter table public.perfiles enable row level security;

drop policy if exists "perfil propio: leer"      on public.perfiles;
drop policy if exists "perfil propio: crear"     on public.perfiles;
drop policy if exists "perfil propio: cambiar"   on public.perfiles;
drop policy if exists "perfil propio: borrar"    on public.perfiles;

create policy "perfil propio: leer"    on public.perfiles for select to authenticated using ((select auth.uid()) = id);
create policy "perfil propio: crear"   on public.perfiles for insert to authenticated with check ((select auth.uid()) = id);
create policy "perfil propio: cambiar" on public.perfiles for update to authenticated using ((select auth.uid()) = id) with check ((select auth.uid()) = id);
create policy "perfil propio: borrar"  on public.perfiles for delete to authenticated using ((select auth.uid()) = id);

-- Sin acceso para quien no ha entrado.
revoke all on public.perfiles from anon;
grant select, insert, update, delete on public.perfiles to authenticated;

-- ---------- Nombres de usuario ----------
-- Al crear la cuenta se elige un nombre de usuario (único). Para entrar vale el correo o el nombre de usuario.
create table if not exists public.usuarios (
  id      uuid primary key references auth.users (id) on delete cascade,
  usuario text not null unique check (usuario ~ '^[a-z0-9._]{3,20}$')
);
alter table public.usuarios enable row level security;
drop policy if exists "usuario propio: leer" on public.usuarios;
create policy "usuario propio: leer" on public.usuarios for select to authenticated using ((select auth.uid()) = id);
revoke all on public.usuarios from anon, authenticated;
grant select on public.usuarios to authenticated;

-- Si al crear la cuenta llega un nombre de usuario en los datos del registro, lo guarda.
create or replace function public.crear_usuario() returns trigger
language plpgsql security definer set search_path = '' as $$
declare nombre text := lower(trim(coalesce(new.raw_user_meta_data ->> 'usuario', '')));
begin
  if nombre = '' then return new; end if;   -- registro por código: el nombre se elige después
  if nombre !~ '^[a-z0-9._]{3,20}$' then raise exception 'usuario_no_valido'; end if;
  insert into public.usuarios (id, usuario) values (new.id, nombre);
  return new;
exception when unique_violation then raise exception 'usuario_ocupado';
end $$;
drop trigger if exists canelita_crear_usuario on auth.users;
create trigger canelita_crear_usuario after insert on auth.users for each row execute function public.crear_usuario();

-- ¿Está libre este nombre? (el servidor lo mira antes de crear la cuenta)
create or replace function public.usuario_disponible(p_usuario text) returns boolean
language sql stable security definer set search_path = '' as $$
  select not exists (select 1 from public.usuarios where usuario = lower(trim(p_usuario)));
$$;

-- Entrar con nombre de usuario: devuelve el correo solo si la contraseña es la buena,
-- así nadie puede averiguar el correo de otro a partir de su nombre de usuario.
create or replace function public.email_para_entrar(p_usuario text, p_password text) returns text
language sql stable security definer set search_path = '' as $$
  select u.email from auth.users u join public.usuarios x on x.id = u.id
  where x.usuario = lower(trim(p_usuario)) and u.encrypted_password is not null
    and u.encrypted_password = extensions.crypt(p_password, u.encrypted_password);
$$;

revoke all on function public.crear_usuario() from public, anon, authenticated;
revoke all on function public.usuario_disponible(text) from public, authenticated;
revoke all on function public.email_para_entrar(text, text) from public, authenticated;
grant execute on function public.usuario_disponible(text) to anon;
grant execute on function public.email_para_entrar(text, text) to anon;

-- Crear cuenta por pasos: tras comprobar el código del correo, el usuario (ya con sesión) elige su nombre. Solo una vez.
create or replace function public.elegir_usuario(p_usuario text) returns text
language plpgsql security definer set search_path = '' as $$
declare nombre text := lower(trim(coalesce(p_usuario, ''))); actual text;
begin
  if auth.uid() is null then raise exception 'sin_sesion'; end if;
  if nombre !~ '^[a-z0-9._]{3,20}$' then raise exception 'usuario_no_valido'; end if;
  select usuario into actual from public.usuarios where id = auth.uid();
  if actual is not null then return actual; end if;
  insert into public.usuarios (id, usuario) values (auth.uid(), nombre);
  return nombre;
exception when unique_violation then raise exception 'usuario_ocupado';
end $$;
revoke all on function public.elegir_usuario(text) from public, anon;
grant execute on function public.elegir_usuario(text) to authenticated;

-- ---------- Mascota de cada usuario ----------
-- Vacía = todavía no ha elegido (la app usa el león y guarda la elección del dispositivo la primera vez).
alter table public.perfiles add column if not exists mascota text;
alter table public.perfiles drop constraint if exists perfiles_mascota_valida;
alter table public.perfiles add constraint perfiles_mascota_valida check (mascota is null or mascota in ('leon', 'chihuahua', 'negro', 'pinguino'));

-- ---------- Sensor vinculado a la cuenta ----------
-- No se guarda ninguna contraseña: solo el permiso de sesión que da LibreLinkUp o Dexcom Share al vincular,
-- cifrado por el servidor con SENSOR_KEY y atado al id del usuario. Cada uno solo ve y cambia el suyo.
create table if not exists public.sensores (
  id          uuid primary key references auth.users (id) on delete cascade,
  proveedor   text not null check (proveedor in ('libre', 'dexcom')),
  cuenta      text not null,                                  -- cuenta de seguidor, enmascarada (pa•••@gmail.com)
  sesion      text not null,                                  -- permiso de sesión cifrado (AES-256-GCM)
  estado      text not null default 'ok' check (estado in ('ok', 'caducada')),
  vinculado   timestamptz not null default now(),
  actualizado timestamptz not null default now()
);
alter table public.sensores enable row level security;
drop policy if exists "sensor propio: leer"    on public.sensores;
drop policy if exists "sensor propio: crear"   on public.sensores;
drop policy if exists "sensor propio: cambiar" on public.sensores;
drop policy if exists "sensor propio: borrar"  on public.sensores;
create policy "sensor propio: leer"    on public.sensores for select to authenticated using ((select auth.uid()) = id);
create policy "sensor propio: crear"   on public.sensores for insert to authenticated with check ((select auth.uid()) = id);
create policy "sensor propio: cambiar" on public.sensores for update to authenticated using ((select auth.uid()) = id) with check ((select auth.uid()) = id);
create policy "sensor propio: borrar"  on public.sensores for delete to authenticated using ((select auth.uid()) = id);
revoke all on public.sensores from anon;
grant select, insert, update, delete on public.sensores to authenticated;
-- Con qué cuenta se vinculó: la de la app Libre/LibreLink de quien lleva el sensor, una de seguidor (LibreLinkUp) o Dexcom Share.
alter table public.sensores add column if not exists metodo text;
alter table public.sensores drop constraint if exists sensores_metodo_valido;
alter table public.sensores add constraint sensores_metodo_valido check (metodo is null or metodo in ('librelink', 'librelinkup', 'share'));

-- ---------- Roles, planes y catálogo de mascotas ----------
-- cuentas: rol (user/legacy/admin) y plan de cada usuario. El usuario lo lee pero no lo puede cambiar.
create table if not exists public.cuentas (
  id      uuid primary key references auth.users (id) on delete cascade,
  rol     text not null default 'user' check (rol in ('user', 'legacy', 'admin')),
  plan    text not null default 'gratis' check (plan in ('gratis')),   -- se añadirán planes al crear las suscripciones
  creado  timestamptz not null default now()
);
alter table public.cuentas enable row level security;
drop policy if exists "cuenta propia: leer" on public.cuentas;
create policy "cuenta propia: leer" on public.cuentas for select to authenticated using ((select auth.uid()) = id);
revoke all on public.cuentas from anon, authenticated;
grant select on public.cuentas to authenticated;
insert into public.cuentas (id) select id from auth.users on conflict (id) do nothing;
-- Rol «legacy» (por encima de admin: todo lo suyo y, además, la demo). En una base ya creada hay que rehacer la comprobación:
alter table public.cuentas drop constraint if exists cuentas_rol_check;
alter table public.cuentas add constraint cuentas_rol_check check (rol in ('user', 'legacy', 'admin'));

create or replace function public.crear_cuenta() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.cuentas (id) values (new.id) on conflict (id) do nothing;
  return new;
end $$;
revoke all on function public.crear_cuenta() from public, anon, authenticated;
drop trigger if exists canelita_crear_cuenta on auth.users;
create trigger canelita_crear_cuenta after insert on auth.users for each row execute function public.crear_cuenta();

-- mascotas: catálogo. gratis = la tiene todo el mundo; si no, hace falta tenerla comprada (o ser admin).
create table if not exists public.mascotas (
  id      text primary key check (id ~ '^[a-z0-9_]{2,30}$'),
  nombre  text not null,
  gratis  boolean not null default false,
  activa  boolean not null default true,
  orden   int not null default 100
);
alter table public.mascotas enable row level security;
drop policy if exists "catalogo: leer" on public.mascotas;
create policy "catalogo: leer" on public.mascotas for select to anon, authenticated using (activa);
revoke all on public.mascotas from anon, authenticated;
grant select on public.mascotas to anon, authenticated;
insert into public.mascotas (id, nombre, gratis, orden) values
  ('leon', 'León', true, 1), ('chihuahua', 'Chihuahua', false, 2), ('negro', 'Perro negro', false, 3), ('pinguino', 'Pingüino', false, 4)
on conflict (id) do nothing;
-- Solo el león es gratis; el resto se desbloquea al comprarlo (o siendo admin).
update public.mascotas set gratis = (id = 'leon') where id in ('leon', 'chihuahua', 'negro', 'pinguino');
-- Colección: nombre propio, personalidad y precio (céntimos; vacío = gratis).
alter table public.mascotas add column if not exists apodo text;
alter table public.mascotas add column if not exists personalidad text;
alter table public.mascotas add column if not exists precio_centimos int check (precio_centimos is null or precio_centimos > 0);
alter table public.mascotas add column if not exists moneda text not null default 'EUR';
update public.mascotas set apodo = 'Noel',    personalidad = 'Valiente y protector. Siempre a tu lado.',     precio_centimos = null where id = 'leon';
update public.mascotas set apodo = 'Morgana', personalidad = 'Pequeña, nerviosa y llena de energía.',       precio_centimos = 299  where id = 'chihuahua';
update public.mascotas set apodo = 'Black',   personalidad = 'Tranquilo y leal. Nada le quita la calma.',   precio_centimos = 299  where id = 'negro';
update public.mascotas set apodo = 'Pablo',   personalidad = 'Elegante y curioso, siempre de etiqueta.',    precio_centimos = 299  where id = 'pinguino';

-- mascotas_usuario: las que tiene cada uno aparte de las gratis (compras, regalos…). Solo lee las suyas.
create table if not exists public.mascotas_usuario (
  usuario  uuid not null references auth.users (id) on delete cascade,
  mascota  text not null references public.mascotas (id),
  origen   text not null default 'compra' check (origen in ('compra', 'regalo', 'promocion')),
  creado   timestamptz not null default now(),
  primary key (usuario, mascota)
);
alter table public.mascotas_usuario enable row level security;
drop policy if exists "mascotas propias: leer" on public.mascotas_usuario;
create policy "mascotas propias: leer" on public.mascotas_usuario for select to authenticated using ((select auth.uid()) = usuario);
revoke all on public.mascotas_usuario from anon, authenticated;
grant select on public.mascotas_usuario to authenticated;

create or replace function public.puede_usar_mascota(p_usuario uuid, p_mascota text) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.mascotas m where m.id = p_mascota and m.activa and (
           m.gratis
        or exists (select 1 from public.cuentas c where c.id = p_usuario and c.rol in ('admin', 'legacy'))
        or exists (select 1 from public.mascotas_usuario mu where mu.usuario = p_usuario and mu.mascota = m.id)));
$$;
revoke all on function public.puede_usar_mascota(uuid, text) from public, anon, authenticated;

alter table public.perfiles drop constraint if exists perfiles_mascota_valida;
alter table public.perfiles drop constraint if exists perfiles_mascota_catalogo;
alter table public.perfiles add constraint perfiles_mascota_catalogo foreign key (mascota) references public.mascotas (id);
create or replace function public.comprobar_mascota() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if new.mascota is not null and (tg_op = 'INSERT' or new.mascota is distinct from old.mascota)
     and not public.puede_usar_mascota(new.id, new.mascota) then
    raise exception 'mascota_bloqueada' using errcode = '42501';
  end if;
  return new;
end $$;
revoke all on function public.comprobar_mascota() from public, anon, authenticated;
drop trigger if exists canelita_comprobar_mascota on public.perfiles;
create trigger canelita_comprobar_mascota before insert or update of mascota on public.perfiles for each row execute function public.comprobar_mascota();

-- Dar o quitar el rol de administrador (solo desde el SQL Editor de Supabase):
--   select public.asignar_rol('correo@ejemplo.com', 'admin');
create or replace function public.asignar_rol(p_email text, p_rol text) returns text
language plpgsql security definer set search_path = '' as $$
declare uid uuid;
begin
  if p_rol not in ('user', 'legacy', 'admin') then raise exception 'rol_no_valido'; end if;
  select id into uid from auth.users where lower(email) = lower(trim(p_email));
  if uid is null then raise exception 'usuario_no_encontrado'; end if;
  insert into public.cuentas (id, rol) values (uid, p_rol) on conflict (id) do update set rol = excluded.rol;
  return p_email || ' → ' || p_rol;
end $$;
revoke all on function public.asignar_rol(text, text) from public, anon, authenticated;

-- ---------- Tienda: compras, desbloqueos y apodos ----------
create table if not exists public.compras (
  id               uuid primary key default gen_random_uuid(),
  usuario          uuid not null references auth.users (id) on delete cascade,
  mascota          text not null references public.mascotas (id),
  proveedor        text not null default 'stripe' check (proveedor in ('stripe', 'apple', 'google', 'manual')),
  referencia       text unique,
  estado           text not null default 'pendiente' check (estado in ('pendiente', 'pagada', 'reembolsada', 'duplicada', 'fallida', 'cancelada')),
  importe_centimos int  not null check (importe_centimos >= 0),
  moneda           text not null default 'EUR',
  creado           timestamptz not null default now(),
  confirmado       timestamptz
);
create unique index if not exists compras_una_pagada on public.compras (usuario, mascota) where estado = 'pagada';
create index if not exists compras_usuario on public.compras (usuario);
alter table public.compras enable row level security;
drop policy if exists "compras propias: leer" on public.compras;
create policy "compras propias: leer" on public.compras for select to authenticated using ((select auth.uid()) = usuario);
revoke all on public.compras from anon, authenticated;
grant select on public.compras to authenticated;

alter table public.mascotas_usuario add column if not exists compra uuid references public.compras (id) on delete set null;
alter table public.mascotas_usuario drop constraint if exists mascotas_usuario_origen_check;
alter table public.mascotas_usuario add constraint mascotas_usuario_origen_check check (origen in ('compra', 'regalo', 'promocion', 'suscripcion'));

create or replace function public.puedo_usar_mascota(p_mascota text) returns boolean
language sql stable security definer set search_path = '' as $$
  select public.puede_usar_mascota((select auth.uid()), p_mascota);
$$;
revoke all on function public.puedo_usar_mascota(text) from public, anon;
grant execute on function public.puedo_usar_mascota(text) to authenticated;

create table if not exists public.apodos (
  usuario     uuid not null references auth.users (id) on delete cascade,
  mascota     text not null references public.mascotas (id),
  apodo       text not null check (char_length(apodo) between 1 and 20 and apodo !~ '[<>{}\\]' and apodo = btrim(apodo)),
  actualizado timestamptz not null default now(),
  primary key (usuario, mascota)
);
alter table public.apodos enable row level security;
drop policy if exists "apodos propios: leer"    on public.apodos;
drop policy if exists "apodos propios: crear"   on public.apodos;
drop policy if exists "apodos propios: cambiar" on public.apodos;
drop policy if exists "apodos propios: borrar"  on public.apodos;
create policy "apodos propios: leer"    on public.apodos for select to authenticated using ((select auth.uid()) = usuario);
create policy "apodos propios: crear"   on public.apodos for insert to authenticated with check ((select auth.uid()) = usuario and public.puedo_usar_mascota(mascota));
create policy "apodos propios: cambiar" on public.apodos for update to authenticated using ((select auth.uid()) = usuario) with check ((select auth.uid()) = usuario and public.puedo_usar_mascota(mascota));
create policy "apodos propios: borrar"  on public.apodos for delete to authenticated using ((select auth.uid()) = usuario);
revoke all on public.apodos from anon, authenticated;
grant select, insert, update, delete on public.apodos to authenticated;

create or replace function public.conceder_compra(p_compra uuid, p_referencia text, p_importe int, p_moneda text) returns text
language plpgsql security definer set search_path = '' as $$
declare c public.compras;
begin
  select * into c from public.compras where id = p_compra for update;
  if not found then return 'no-existe'; end if;
  if c.estado = 'pagada' then return 'ya'; end if;
  if c.estado in ('reembolsada', 'duplicada') then return c.estado; end if;
  if p_importe <> c.importe_centimos or upper(p_moneda) <> upper(c.moneda) then
    update public.compras set estado = 'fallida', referencia = coalesce(p_referencia, referencia) where id = c.id;
    return 'importe';
  end if;
  if public.puede_usar_mascota(c.usuario, c.mascota) then
    update public.compras set estado = 'duplicada', referencia = coalesce(p_referencia, referencia), confirmado = now() where id = c.id;
    return 'duplicada';
  end if;
  update public.compras set estado = 'pagada', referencia = coalesce(p_referencia, referencia), confirmado = now() where id = c.id;
  insert into public.mascotas_usuario (usuario, mascota, origen, compra) values (c.usuario, c.mascota, 'compra', c.id)
    on conflict (usuario, mascota) do nothing;
  return 'concedida';
end $$;
create or replace function public.revocar_compra(p_referencia text) returns text
language plpgsql security definer set search_path = '' as $$
declare c public.compras;
begin
  select * into c from public.compras where referencia = p_referencia for update;
  if not found then return 'no-existe'; end if;
  update public.compras set estado = 'reembolsada' where id = c.id;
  delete from public.mascotas_usuario where compra = c.id;
  return 'revocada';
end $$;
revoke all on function public.conceder_compra(uuid, text, int, text) from public, anon, authenticated;
revoke all on function public.revocar_compra(text) from public, anon, authenticated;
grant execute on function public.conceder_compra(uuid, text, int, text) to service_role;
grant execute on function public.revocar_compra(text) to service_role;
grant select, insert, update on public.compras to service_role;
grant select, insert, delete on public.mascotas_usuario to service_role;

-- IMPORTANTE (en el panel de Supabase, no aquí): las plantillas de los correos están en servidor/correos/.
--   Authentication → Emails: "Confirm sign up" ← confirmar-registro.html, "Magic link or OTP" ← codigo-acceso.html,
--   "Reset password" ← recuperar-contrasena.html.
--   Authentication → URL Configuration: Site URL y Redirect URLs con la dirección de la app (mira servidor/LEEME.txt).

-- ---------- Avisos con la app cerrada (notificaciones push) ----------
-- Una fila por dispositivo suscrito: la dirección de su servicio de notificaciones, sus dos claves y sus ajustes de avisos.
-- Solo la toca el servidor con la clave de servicio: no hay políticas, así que ni los usuarios ni la clave pública la ven.
create table if not exists public.avisos_push (
  endpoint    text primary key,
  usuario     uuid not null references auth.users (id) on delete cascade,
  p256dh      text not null,
  auth        text not null,
  ajustes     jsonb not null default '{}'::jsonb,
  creado      timestamptz not null default now(),
  actualizado timestamptz not null default now()
);
create index if not exists avisos_push_usuario on public.avisos_push (usuario);
alter table public.avisos_push enable row level security;
revoke all on public.avisos_push from anon, authenticated;

-- ---------- Accesorios del probador (se desbloquean de uno en uno) ----------
-- Una compra es de una mascota o de un accesorio. Admin y legacy los tienen todos (lo decide el servidor); los demás, los
-- que haya aquí. Como con las mascotas, cada uno solo lee los suyos y solo el servidor (clave de servicio) puede concederlos.
alter table public.compras alter column mascota drop not null;
alter table public.compras add column if not exists accesorio text check (accesorio is null or accesorio ~ '^(cabeza|cara|cuello)_[a-z0-9]{1,30}$');
alter table public.compras drop constraint if exists compras_una_cosa;
alter table public.compras add constraint compras_una_cosa check ((mascota is null) <> (accesorio is null));
create unique index if not exists compras_una_pagada_accesorio on public.compras (usuario, accesorio) where estado = 'pagada' and accesorio is not null;
create table if not exists public.accesorios_usuario (
  usuario   uuid not null references auth.users (id) on delete cascade,
  accesorio text not null check (accesorio ~ '^(cabeza|cara|cuello)_[a-z0-9]{1,30}$'),
  origen    text not null default 'compra' check (origen in ('compra', 'regalo', 'promocion', 'suscripcion')),
  compra    uuid references public.compras (id) on delete set null,
  creado    timestamptz not null default now(),
  primary key (usuario, accesorio)
);
alter table public.accesorios_usuario enable row level security;
drop policy if exists "accesorios propios: leer" on public.accesorios_usuario;
create policy "accesorios propios: leer" on public.accesorios_usuario for select to authenticated using ((select auth.uid()) = usuario);
revoke all on public.accesorios_usuario from anon, authenticated;
grant select on public.accesorios_usuario to authenticated;
grant select, insert, delete on public.accesorios_usuario to service_role;

create or replace function public.conceder_compra(p_compra uuid, p_referencia text, p_importe int, p_moneda text) returns text
language plpgsql security definer set search_path = '' as $$
declare c public.compras;
begin
  select * into c from public.compras where id = p_compra for update;
  if not found then return 'no-existe'; end if;
  if c.estado = 'pagada' then return 'ya'; end if;
  if c.estado in ('reembolsada', 'duplicada') then return c.estado; end if;
  if p_importe <> c.importe_centimos or upper(p_moneda) <> upper(c.moneda) then
    update public.compras set estado = 'fallida', referencia = coalesce(p_referencia, referencia) where id = c.id;
    return 'importe';
  end if;
  if (c.accesorio is not null and exists (select 1 from public.accesorios_usuario a where a.usuario = c.usuario and a.accesorio = c.accesorio))
     or (c.accesorio is null and public.puede_usar_mascota(c.usuario, c.mascota)) then
    update public.compras set estado = 'duplicada', referencia = coalesce(p_referencia, referencia), confirmado = now() where id = c.id;
    return 'duplicada';
  end if;
  update public.compras set estado = 'pagada', referencia = coalesce(p_referencia, referencia), confirmado = now() where id = c.id;
  if c.accesorio is not null then
    insert into public.accesorios_usuario (usuario, accesorio, origen, compra) values (c.usuario, c.accesorio, 'compra', c.id)
      on conflict (usuario, accesorio) do nothing;
  else
    insert into public.mascotas_usuario (usuario, mascota, origen, compra) values (c.usuario, c.mascota, 'compra', c.id)
      on conflict (usuario, mascota) do nothing;
  end if;
  return 'concedida';
end $$;
create or replace function public.revocar_compra(p_referencia text) returns text
language plpgsql security definer set search_path = '' as $$
declare c public.compras;
begin
  select * into c from public.compras where referencia = p_referencia for update;
  if not found then return 'no-existe'; end if;
  update public.compras set estado = 'reembolsada' where id = c.id;
  delete from public.mascotas_usuario where compra = c.id;
  delete from public.accesorios_usuario where compra = c.id;
  return 'revocada';
end $$;
revoke all on function public.conceder_compra(uuid, text, int, text) from public, anon, authenticated;
revoke all on function public.revocar_compra(text) from public, anon, authenticated;
grant execute on function public.conceder_compra(uuid, text, int, text) to service_role;
grant execute on function public.revocar_compra(text) to service_role;
