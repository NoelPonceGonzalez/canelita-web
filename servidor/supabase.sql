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

-- IMPORTANTE (en el panel de Supabase, no aquí): las plantillas de los correos están en servidor/correos/.
--   Authentication → Emails: "Confirm sign up" ← confirmar-registro.html, "Magic link or OTP" ← codigo-acceso.html,
--   "Reset password" ← recuperar-contrasena.html.
--   Authentication → URL Configuration: Site URL y Redirect URLs con la dirección de la app (mira servidor/LEEME.txt).
