# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Identity rules for an HVAC system or device that the HB Rooms it serves share (Ventilation, Hot Water, Renewables)."""

import uuid

try:
    from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
except ImportError:
    pass  # IronPython 2.7

try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


def check_system_identifier(_system, _system_class, _kind):
    # type: (Any, type, str) -> None
    """Raise if the object is not a _system_class, or its identifier is not nonblank text (or a UUID).

    Arguments:
    ----------
        * _system (Any): The object to check.
        * _system_class (type): The system class it must be, such as PhHotWaterSystem.
        * _kind (str): The system's name in messages, such as 'Hot Water System'.
    """
    if not isinstance(_system, _system_class):
        raise TypeError("Expected a {}. Got: {!r}.".format(_system_class.__name__, _system))
    raw = _system._identifier  # -- Before str(): 1 and "1", or None and "None", must not pass as one
    if isinstance(raw, uuid.UUID):
        return
    if not isinstance(raw, _TEXT) or not raw.strip():
        raise ValueError("A {} needs a nonblank text identifier. Got: {!r}.".format(_kind, raw))


def distinct_systems(_sources, _system_class, _kind, _check_children):
    # type: (Iterable[Tuple[str, Optional[Any]]], type, str, Callable[[Any, str], None]) -> List[Any]
    """Return one system per identifier, in the order the sources first use them.

    The same identifier on several HB Rooms is one installation serving all of them.
    Raise ValueError if two different systems share an identifier, before either is
    chosen. Systems compare by has_same_configuration() (the exporter-assigned 'id_num'
    is not compared). Every system object's children are checked, since a copy can
    serialize equal to its first occurrence yet hold a child its file would drop.

    Arguments:
    ----------
        * _sources (Iterable[Tuple[str, Optional[Any]]]): Each source's name (for messages,
            such as an HB Room's display name) with its system, or None.
        * _system_class (type): The system class, such as PhHotWaterSystem.
        * _kind (str): The system's name in messages, such as 'Hot Water System'.
        * _check_children (Callable[[Any, str], None]): Raises if one system's children conflict.

    Returns:
    --------
        * List[Any]: The distinct systems.
    """
    found = {}  # type: Dict[str, Tuple[Any, str]]
    order = []  # type: List[str]
    checked = []  # type: List[Any] # -- Held, so a generated copy's id is never reused while we run
    for source_name, system in _sources:
        if system is None:
            continue
        check_system_identifier(system, _system_class, _kind)
        if not any(system is c for c in checked):  # -- A shared object is checked once
            checked.append(system)
            _check_children(system, source_name)
        first = found.get(system.identifier)
        if first is None:
            found[system.identifier] = (system, source_name)
            order.append(system.identifier)
        elif not first[0].has_same_configuration(system):
            raise ValueError(
                "Two different {kind}s share the identifier '{id}': '{a}' on {a_src} and '{b}' on {b_src} "
                "(they differ in: {diff}). A {kind} is one installation. Recompute every branch that carries "
                "it, or give a separate installation its own new {kind}.".format(
                    kind=_kind,
                    id=system.identifier,
                    a=first[0].display_name,
                    a_src=first[1],
                    b=system.display_name,
                    b_src=source_name,
                    diff=differences(first[0], system),
                )
            )
    return [found[k][0] for k in order]


def differences(_a, _b):
    # type: (Any, Any) -> str
    """Name the top-level fields in which two systems' durable dicts differ."""
    if type(_a) is not type(_b):
        return "type ({} and {})".format(type(_a).__name__, type(_b).__name__)
    a, b = _a.durable_dict(), _b.durable_dict()
    return ", ".join(sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)))
