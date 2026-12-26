"""Setup, learning commands and building devices in the UI."""

from __future__ import annotations

import asyncio
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_DEVICE_ID, CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, selector

from .codes import parse_edited
from .const import (
    CONF_ACTION,
    CONF_CODE,
    CONF_REPEAT,
    CONF_STATE_ENTITY,
    CONF_STEPS,
    DOMAIN,
    HAS_STATE_ENTITY,
    HAS_STEPS,
    LEARN_TIMEOUT,
    LIST_ROLES,
    NEEDS_POWER,
    ROLES,
    SUBENTRY_COMMAND,
)


def _hub_schema(hass: HomeAssistant) -> vol.Schema:
    actions = sorted(
        name
        for name in hass.services.async_services_for_domain("esphome")
        if name.endswith("send_raw")
    )
    default = {"default": actions[0]} if len(actions) == 1 else {}
    return vol.Schema(
        {
            vol.Required(CONF_ACTION, **default): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=actions,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(CONF_DEVICE_ID): selector.DeviceSelector(
                selector.DeviceSelectorConfig(integration="esphome")
            ),
        }
    )


class IrMateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add an IR Mate."""

    VERSION = 1

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        return {
            SUBENTRY_COMMAND: CommandFlow,
            **{kind: DeviceFlow for kind in ROLES},
        }

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            action = user_input[CONF_ACTION].strip().removeprefix("esphome.")
            if not self.hass.services.has_service("esphome", action):
                errors[CONF_ACTION] = "action_not_found"
            else:
                data = {**user_input, CONF_ACTION: action}
                await self.async_set_unique_id(action)
                if self.source == "reconfigure":
                    return self.async_update_and_abort(
                        self._get_reconfigure_entry(), data=data, unique_id=action
                    )
                self._abort_if_unique_id_configured()
                title = "IR Mate"
                if device_id := data.get(CONF_DEVICE_ID):
                    if device := dr.async_get(self.hass).async_get(device_id):
                        title = device.name_by_user or device.name or title
                return self.async_create_entry(title=title, data=data)

        schema = _hub_schema(self.hass)
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        elif self.source == "reconfigure":
            schema = self.add_suggested_values_to_schema(
                schema, self._get_reconfigure_entry().data
            )
        return self.async_show_form(
            step_id="reconfigure" if self.source == "reconfigure" else "user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self.async_step_user(user_input)


class CommandFlow(ConfigSubentryFlow):
    """Learn a command, try it out and name it."""

    def __init__(self) -> None:
        self._task: asyncio.Task[list[int]] | None = None
        self._code: list[int] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        if self._get_entry().state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        return await self.async_step_learn()

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        if self._get_entry().state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        self._code = list(self._get_reconfigure_subentry().data[CONF_CODE])
        return await self.async_step_learned()

    async def async_step_learn(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        if self._task is None:
            hub = self._get_entry().runtime_data
            self._task = self.hass.async_create_task(
                hub.async_learn(LEARN_TIMEOUT), eager_start=False
            )
        if not self._task.done():
            return self.async_show_progress(
                step_id="learn",
                progress_action="waiting",
                progress_task=self._task,
            )
        task, self._task = self._task, None
        try:
            self._code = task.result()
        except TimeoutError:
            return self.async_show_progress_done(next_step_id="timeout")
        return self.async_show_progress_done(next_step_id="learned")

    async def async_step_timeout(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        return self.async_show_menu(step_id="timeout", menu_options=["learn", "raw"])

    async def async_step_learned(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        return self.async_show_menu(
            step_id="learned",
            menu_options=["test", "raw", "save", "learn"],
            description_placeholders={"length": str(len(self._code))},
        )

    async def async_step_raw(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if code := parse_edited(user_input[CONF_CODE]):
                self._code = code
                return await self.async_step_learned()
            errors[CONF_CODE] = "invalid_code"

        schema = vol.Schema(
            {
                vol.Required(CONF_CODE): selector.TextSelector(
                    selector.TextSelectorConfig(multiline=True)
                )
            }
        )
        text = user_input[CONF_CODE] if user_input else ", ".join(map(str, self._code))
        return self.async_show_form(
            step_id="raw",
            data_schema=self.add_suggested_values_to_schema(schema, {CONF_CODE: text}),
            errors=errors,
        )

    async def async_step_test(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        try:
            await self._get_entry().runtime_data.async_send_code(self._code)
        except HomeAssistantError:
            return self.async_abort(reason="send_failed")
        return await self.async_step_learned()

    async def async_step_save(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        reconfigure = self.source == "reconfigure"
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            own = self._get_reconfigure_subentry().subentry_id if reconfigure else None
            taken = any(
                sub.subentry_type == SUBENTRY_COMMAND
                and sub.subentry_id != own
                and sub.title.casefold() == name.casefold()
                for sub in self._get_entry().subentries.values()
            )
            if not name or taken:
                errors[CONF_NAME] = "name_taken"
            else:
                data = {
                    CONF_NAME: name,
                    CONF_CODE: self._code,
                    CONF_REPEAT: int(user_input[CONF_REPEAT]),
                }
                if reconfigure:
                    return self.async_update_and_abort(
                        self._get_entry(),
                        self._get_reconfigure_subentry(),
                        title=name,
                        data=data,
                    )
                return self.async_create_entry(title=name, data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): str,
                vol.Required(CONF_REPEAT, default=1): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=10, mode=selector.NumberSelectorMode.BOX
                    )
                ),
            }
        )
        if user_input is not None or reconfigure:
            schema = self.add_suggested_values_to_schema(
                schema, user_input or self._get_reconfigure_subentry().data
            )
        return self.async_show_form(step_id="save", data_schema=schema, errors=errors)

    @callback
    def async_remove(self) -> None:
        """Stop waiting when the dialog is closed."""
        if self._task is not None:
            self._task.cancel()


class DeviceFlow(ConfigSubentryFlow):
    """Assign learned commands to a light, switch, fan, cover or media player."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        kind = self.handler[1]
        reconfigure = self.source == "reconfigure"
        commands = sorted(
            (
                selector.SelectOptionDict(value=sub.subentry_id, label=sub.title)
                for sub in self._get_entry().subentries.values()
                if sub.subentry_type == SUBENTRY_COMMAND
            ),
            key=lambda option: option["label"].casefold(),
        )
        if not commands:
            return self.async_abort(reason="no_commands")

        errors: dict[str, str] = {}
        if user_input is not None:
            power = "toggle" in user_input or ("on" in user_input and "off" in user_input)
            assigned = any(
                user_input.get(role)
                for role in (*ROLES[kind], LIST_ROLES.get(kind, ""))
            )
            if kind in NEEDS_POWER and not power:
                errors["base"] = "needs_power"
            elif not assigned:
                errors["base"] = "needs_command"
            else:
                title = user_input[CONF_NAME]
                if reconfigure:
                    return self.async_update_and_abort(
                        self._get_entry(),
                        self._get_reconfigure_subentry(),
                        title=title,
                        data=user_input,
                    )
                return self.async_create_entry(title=title, data=user_input)

        def select(multiple: bool = False) -> selector.SelectSelector:
            return selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=commands,
                    multiple=multiple,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            )

        fields: dict[Any, Any] = {vol.Required(CONF_NAME): str}
        for role in ROLES[kind]:
            fields[vol.Optional(role)] = select()
        if kind in LIST_ROLES:
            fields[vol.Optional(LIST_ROLES[kind])] = select(multiple=True)
        if kind in HAS_STEPS:
            fields[vol.Required(CONF_STEPS, default=HAS_STEPS[kind])] = (
                selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=2, max=50, mode=selector.NumberSelectorMode.BOX
                    )
                )
            )
        if kind in HAS_STATE_ENTITY:
            fields[vol.Optional(CONF_STATE_ENTITY)] = selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["binary_sensor", "sensor", "switch", "input_boolean"]
                )
            )

        schema = vol.Schema(fields)
        if user_input is not None or reconfigure:
            schema = self.add_suggested_values_to_schema(
                schema, user_input or self._get_reconfigure_subentry().data
            )
        return self.async_show_form(
            step_id="reconfigure" if reconfigure else "user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        return await self.async_step_user(user_input)
