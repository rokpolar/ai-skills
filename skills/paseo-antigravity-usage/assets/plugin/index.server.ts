import { homedir } from "node:os";
import { join } from "node:path";
import type { PluginServerContext } from "@getpaseo/plugin/server";
import { execCommand } from "@getpaseo/plugin/server";
import { hashAccountKey, windowFromUsedPct, toneFromUsedPct, unavailable } from "@getpaseo/plugin/server/usage";
import { z } from "zod";

const helper = join(homedir(), ".paseo", "agy2-skill", "agy2");
const provider = "agy2-isolated";
const bucket = z.object({
  id: z.string(), name: z.string(), window: z.string(),
  remaining_fraction: z.number().min(0).max(1).nullish(),
  reset_time: z.string().nullish(), disabled: z.boolean().optional()
});
const response = z.object({
  status: z.literal("SUCCESS"),
  command: z.object({name:z.literal("usage"), data:z.object({
    groups:z.array(z.object({name:z.string(), buckets:z.array(bucket)}))
  })})
});

export default function contribute(server: PluginServerContext) {
  server.registerUsageSource({
    id: "agy2-usage", label: "agy 2", refresh: "manual",
    input: z.object({}).strict(),
    discover: scope => scope.kind === "global" || scope.provider === provider
      ? [{key:hashAccountKey(provider), input:{}}] : [],
    fetch: async () => {
      try {
        await execCommand(helper, ["status"], { timeout:5000 });
      } catch {
        return unavailable({kind:"no_quota", detail:"Check agy 2 sign-in with ~/.paseo/agy2-skill/agy2 status"});
      }
      try {
        const {stdout} = await execCommand(helper, ["report"], { timeout:18000, maxBuffer:1048576 });
        const data = JSON.parse(stdout);
        if (data.status === "VERIFY")
          return unavailable({kind:"no_quota", detail:"Google 계정 추가 확인 필요. 터미널에서 ~/.paseo/agy2-skill/agy2 usage 실행 후 Google 확인 링크를 여세요."});
        if (data.status === "INELIGIBLE")
          return unavailable({kind:"no_quota", detail:"Google에서 agy 2 계정의 Antigravity 이용 자격을 확인하지 못했습니다."});
        const groups = response.parse(data).command.data.groups;
        const windows = groups.flatMap(g => g.buckets.flatMap(b => {
          if (b.disabled || b.remaining_fraction == null) return [];
          const used = 100 * (1-b.remaining_fraction);
          const model = g.name.replace(/\s+models$/i,"");
          const label = b.window === "5h" ? "5h" : b.name.replace(/(?:\s+Limit)?\s+Remaining$/i,"");
          return [windowFromUsedPct({
            id:b.id, label:model+" · "+label, shortLabel:model+" "+(b.window==="weekly"?"wk":b.window),
            summary:b.window==="weekly", utilizationPct:used, tone:toneFromUsedPct(used),
            durationSeconds:b.window==="weekly"?604800:b.window==="5h"?18000:undefined,
            resetsAt:b.reset_time && Date.parse(b.reset_time)>0 ? b.reset_time : null
          })];
        }));
        return windows.length ? {status:"available", windows} : unavailable({kind:"no_quota",detail:"No active agy 2 quota"});
      } catch {
        throw new Error("Could not retrieve agy 2 quota. Check ~/.paseo/agy2-skill/agy2 usage");
      }
    }
  });
  return () => {};
}
