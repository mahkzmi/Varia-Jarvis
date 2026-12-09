"""VariaJarvis AI Irrigation Copilot orchestration layer (no model/API dependency)."""
from __future__ import annotations
from .models import AgentRequest, AgentResponse
from .profile_store import InMemoryFarmProfileStore
from .validation import apply_profile_updates, ProfileValidationError
from .intent import detect_intent
from .toolkit import calculate_crop_water_demand, assess_root_zone, MissingInputError

HELP_EN = ("I can help estimate crop water demand and assess root-zone irrigation need. "
           "Start by sharing your location, crop/cultivar, soil field capacity (FC), "
           "wilting point (WP), effective root depth, and a documented crop coefficient (Kc). "
           "For a daily assessment, also provide ET0 (mm/day) and current root-zone depletion (mm).")
HELP_FA = ("می‌توانم نیاز آبی گیاه و وضعیت نیاز به آبیاری ناحیه ریشه را برآورد کنم. "
           "برای شروع، موقعیت، محصول و رقم، ظرفیت زراعی (FC)، نقطه پژمردگی دائم (WP)، "
           "عمق مؤثر ریشه و ضریب گیاهی Kc همراه با منبع آن را ثبت کنید. "
           "برای ارزیابی روزانه، ET0 بر حسب میلی‌متر در روز و تخلیه فعلی ناحیه ریشه بر حسب میلی‌متر نیز لازم است.")

class VariaJarvisAgent:
    def __init__(self, profile_store=None):
        self.profile_store = profile_store or InMemoryFarmProfileStore()

    def respond(self, request: AgentRequest) -> AgentResponse:
        profile = self.profile_store.get(request.farm_id)
        language = (request.language or profile.language or "en").lower()
        fa = language.startswith("fa") or any("\u0600" <= c <= "\u06ff" for c in request.text)
        language = "fa" if fa else "en"
        intent = detect_intent(request.text)
        ctx = request.context or {}

        if intent == "help":
            return AgentResponse(HELP_FA if fa else HELP_EN, intent, language)

        if intent == "profile_update":
            updates = ctx.get("profile_updates", {})
            if not updates:
                msg = ("مشخصات مزرعه را به‌صورت فیلدهای ساختاریافته ارسال کنید؛ مثلاً crop، cultivar، "
                       "location_name، theta_fc و theta_wp." if fa else
                       "Send farm details as structured profile_updates, such as crop, cultivar, "
                       "location_name, theta_fc and theta_wp.")
                return AgentResponse(msg, intent, language, status="needs_input")
            try:
                updated = apply_profile_updates(profile, updates)
                self.profile_store.save(updated)
                msg = "مشخصات مزرعه ذخیره شد." if fa else "Farm profile updated."
                return AgentResponse(msg, intent, language, data={"farm_profile": updated.to_dict()})
            except ProfileValidationError as exc:
                return AgentResponse(str(exc), intent, language, status="invalid_input")

        if intent == "etc":
            if "et0_mm_day" not in ctx:
                return self._missing(intent, language, ["et0_mm_day"], fa)
            try:
                result = calculate_crop_water_demand(profile, ctx["et0_mm_day"], ctx.get("kc"))
                return AgentResponse((f"ETc برآوردی: {result['etc_mm_day']:.2f} میلی‌متر در روز." if fa else
                                      f"Estimated ETc: {result['etc_mm_day']:.2f} mm/day."), intent, language,
                                     data=result, assumptions=["Single crop-coefficient method: ETc = Kc × ET0"],
                                     warnings=self._kc_warnings(profile, ctx))
            except MissingInputError as exc:
                return self._missing(intent, language, exc.fields, fa)
            except (TypeError, ValueError) as exc:
                return AgentResponse(str(exc), intent, language, status="invalid_input")

        if intent in {"soil_status", "irrigation_advice"}:
            if "depletion_mm" not in ctx:
                return self._missing(intent, language, ["depletion_mm (measured or estimated root-zone depletion)"], fa)
            try:
                result = assess_root_zone(profile, ctx["depletion_mm"])
                if intent == "irrigation_advice":
                    if result["irrigate_now"]:
                        msg = (f"بر اساس ورودی‌ها، تخلیه از آستانه RAW عبور کرده است؛ نیاز به آبیاری وجود دارد. "
                               f"آب خالص بازپرکنی مدل: {result['net_refill_mm']:.1f} میلی‌متر." if fa else
                               f"Based on the supplied inputs, depletion has reached the RAW threshold. Irrigation is indicated. "
                               f"Modelled net refill: {result['net_refill_mm']:.1f} mm.")
                    else:
                        msg = (f"بر اساس ورودی‌ها هنوز به آستانه RAW نرسیده‌اید. تخلیه فعلی {result['depletion_mm']:.1f} و آستانه {result['raw_mm']:.1f} میلی‌متر است." if fa else
                               f"The supplied depletion has not reached the RAW threshold. Current depletion is {result['depletion_mm']:.1f} mm; RAW is {result['raw_mm']:.1f} mm.")
                else:
                    msg = (f"TAW={result['taw_mm']:.1f} و RAW={result['raw_mm']:.1f} میلی‌متر است." if fa else
                           f"Total available water (TAW) is {result['taw_mm']:.1f} mm; readily available water (RAW) is {result['raw_mm']:.1f} mm.")
                return AgentResponse(msg, intent, language, data=result,
                    assumptions=["Single, uniform root-zone bucket; depletion is supplied by the user/context."],
                    warnings=["This is not a spatial drip-wetting model.", "The depletion fraction p and root depth must be locally justified."])
            except MissingInputError as exc:
                return self._missing(intent, language, exc.fields, fa)
            except (TypeError, ValueError) as exc:
                return AgentResponse(str(exc), intent, language, status="invalid_input")

        msg = ("درخواست را دقیق‌تر بیان کنید. می‌توانم ETc را محاسبه کنم، وضعیت آب ناحیه ریشه را بررسی کنم یا نیاز به آبیاری را ارزیابی کنم." if fa else
               "Please be more specific. I can calculate ETc, assess root-zone water status, or evaluate whether the supplied depletion has reached the irrigation threshold.")
        return AgentResponse(msg, intent, language, status="needs_clarification")

    @staticmethod
    def _missing(intent, language, fields, fa):
        if fa:
            return AgentResponse("برای محاسبه قابل اتکا، این داده‌ها لازم‌اند: " + "؛ ".join(fields),
                                 intent, language, status="needs_input", missing_fields=list(fields))
        return AgentResponse("These inputs are required for a defensible calculation: " + "; ".join(fields),
                             intent, language, status="needs_input", missing_fields=list(fields))

    @staticmethod
    def _kc_warnings(profile, ctx):
        if ctx.get("kc_source"):
            return [f"Kc source supplied: {ctx['kc_source']}. Transferability to this field has not been independently verified."]
        if profile.kc is not None:
            return ["Kc is stored in the farm profile, but its source and local validation status are not verified."]
        return ["Kc was supplied for this calculation; local validation for Mazafati date palm in Bam is not established."]
