import sys
import logging

logger = logging.getLogger(__name__)

text_type = str


class SingletonNotExistError(Exception):
    """Raised when getting a Singleton that does not exist.
        Args:
            singleton_cls_name: `__name__` of the Singleton class that has no
                instance.
            message (optional): Explanation of the error.
        """

    def __init__(self,
                 singleton_cls_name: __name__,
                 message: str = None):
        self.singleton_cls_name = singleton_cls_name
        self.message = message


class SingletonRefsExistError(Exception):
    """Raised when resetting Singleton class but refs to current instance exist.
    Args:
        singleton_cls_name: `__name__` of the Singleton class that still has
            refs to the current Singleton instance.
        message (optional): Explanation of the error.
    """

    def __init__(self,
                 singleton_cls_name: __name__,
                 message: str = None):
        self.singleton_cls_name = singleton_cls_name
        self.message = message


class Singleton(type):
    """A Singleton metaclass ensures at most one instance of a class exists"""
    __instance = None

    def __new__(mcs, name, bases, namespace, **kwds):
        cls_methods = ['get_singleton',
                       'get_or_init_singleton',
                       '_reset_singleton']
        for cls_method in cls_methods:
            namespace[cls_method] = classmethod(getattr(mcs, cls_method))
        return type.__new__(mcs, name, bases, namespace)

    def get_singleton(cls):
        """Returns the Singleton instance if it exists.
        Raises:
            SingletonNotExistError: Singleton instance yet to be created.
        """
        if cls.__instance is None:
            raise SingletonNotExistError(cls.__qualname__)
        return cls.__instance

    def get_or_init_singleton(cls, *args, **kwargs):
        """Returns the Singleton instance if it exists else calls `__init__`.
        Warning: The arguments are not used, and hence not checked, if the
        Singleton instance already exists even if `check_args=True`.
        """
        if cls.__instance is None:
            return Singleton.__call__(cls, *args, **kwargs)
        return cls.__instance

    def _reset_singleton(cls):
        """Removes the Singleton class's reference to the Singleton instance.
        Raises:
            SingletonRefsExistError: Raised if there exist objects that refer
                to the current Singleton instance if it exists.
        """
        if cls.__instance is not None:
            # sub 2 to remove `getrefcount` arg ref and `cls.__instance` ref
            n_refs = sys.getrefcount(cls.__instance) - 2
            if n_refs > 0:
                err_msg = ('failed to reset %s: %d ref(s) to the Singleton '
                           'instance still exist') % (cls.__qualname__, n_refs)
                raise SingletonRefsExistError(cls.__qualname__, err_msg)

    def __call__(cls, *args, **kwargs):

        if cls.__instance is None:
            cls.__instance = super(Singleton, cls).__call__(*args, **kwargs)
            logger.info(cls.__instance)
        return cls.__instance

    def __getattr__(self, item):
        return getattr(self.__instance, item)

    @classmethod
    def __instancecheck__(mcs, instance):
        """
        Helper for isinstance check
        """
        return True if instance.__class__ is mcs else isinstance(instance.__class__, mcs)

    @classmethod
    def __subclasscheck__(mcs, subclass):
        """
        Helper for subclass check
        """
        candidates = mcs.__dict__.get("__subclass__", set()) | {mcs}
        return any(c in candidates for c in subclass.mro())
