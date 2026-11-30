-- "Atleta Mais Condores": cada atleta vota em 3 atletas diferentes (cada voto vale 1 ponto).
-- Quem já tinha votado uma vez fica com aquele voto e completa os outros 2.
--
-- Cada voto ocupa uma "vaga" (ordem 1, 2 ou 3) do eleitor. O banco garante:
--   - no máximo 3 votos por atleta (vagas 1..3, sem repetir vaga);
--   - não votar duas vezes na mesma pessoa;
--   - não votar em si mesmo (regra que já existia).
-- (ordem tem padrão 1 para a versão antiga do app continuar funcionando até a nova ir ao ar.)
-- Se duas telas do mesmo atleta votarem ao mesmo tempo, a segunda bate na vaga repetida e é recusada.

alter table public.cond_votos_atleta_mais_condores
  add column if not exists ordem smallint not null default 1;
alter table public.cond_votos_atleta_mais_condores
  drop constraint if exists cond_votos_amc_um_voto_por_atleta,
  drop constraint if exists cond_votos_amc_ordem_valida,
  drop constraint if exists cond_votos_amc_vaga_unica,
  drop constraint if exists cond_votos_amc_um_voto_por_votado,
  add constraint cond_votos_amc_ordem_valida check (ordem between 1 and 3),
  add constraint cond_votos_amc_vaga_unica unique (eleitor_id, ordem),
  add constraint cond_votos_amc_um_voto_por_votado unique (eleitor_id, votado_id);

grant insert (eleitor_id, votado_id, ordem) on public.cond_votos_atleta_mais_condores to authenticated;

-- o atleta logado vê em quem ELE MESMO já votou (para o pop-up não repetir); ninguém vê o voto dos outros
create or replace function public.cond_meus_votos()
returns table (votado_id uuid, ordem smallint)
language sql stable security definer set search_path = public
as $$
  select v.votado_id, v.ordem from public.cond_votos_atleta_mais_condores v
   where v.eleitor_id = public.cond_meu_atleta()
   order by v.ordem
$$;
revoke all on function public.cond_meus_votos() from public, anon;
grant execute on function public.cond_meus_votos() to authenticated;

-- resultado (só diretoria): "faltam_votar" agora conta quem ainda não deu os 3 votos
create or replace function public.cond_votacao_resultado()
returns json language plpgsql stable security definer set search_path = public
as $$
declare v json;
begin
  if not public.cond_sou_diretoria() then raise exception 'Só a diretoria pode ver o resultado.'; end if;
  select json_build_object(
    'total_votos', (select count(*) from public.cond_votos_atleta_mais_condores),
    'total_atletas', (select count(*) from public.cond_atletas where ativo),
    'votos_por_atleta', 3,
    'faltam_votar', (select count(*) from public.cond_atletas a where a.ativo
                       and (select count(*) from public.cond_votos_atleta_mais_condores v where v.eleitor_id = a.id) < 3),
    'ranking', coalesce((
      select json_agg(r order by r.votos desc, r.nome)
        from (select a.id as atleta_id, a.nome, a.numero, count(*)::int as votos
                from public.cond_votos_atleta_mais_condores v
                join public.cond_atletas a on a.id = v.votado_id
               group by a.id, a.nome, a.numero) r
    ), '[]'::json)
  ) into v;
  return v;
end $$;
revoke all on function public.cond_votacao_resultado() from public, anon;
grant execute on function public.cond_votacao_resultado() to authenticated;
