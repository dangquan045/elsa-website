var elsaPackages = [
  'one_month_credit',
  'three_months_credit',
  'six_months_credit',
  'one_year_credit',
  'two_years_credit',
  'lifetime_membership',
  'oxford_starter',
  'oxford_elementary',
  'oxford_pre_intermediate',
  'oxford_intermediate',
  'oxford_upper_intermediate',
  'oxford_advanced',
  'oxford_all_books',
  'one_month_credit_premium',
  'three_months_credit_premium',
  'one_year_credit_premium',
  'lifetime_membership_premium',
  'one_month_credit_nova_premium',
  'three_months_credit_nova_premium',
  'one_year_credit_nova_premium',
  'lifetime_membership_nova_premium',
];

var isMembershipExist = function(packages, membership) {
  var result = false;
  if (Array.isArray(membership) && membership.length > 0) {
    for(let i = 0; i < membership.length; i++) {
      if (packages.includes(membership[i])) {
        result = true;
      } else {
        result = false;
        break;
      }
    }
  } else {
    result = false;
  }
  return result;
};

var buildMembership = function(arrayPackages) {
  var membershipString = '';
  if (arrayPackages.length < 1) return;
  if (arrayPackages.length === 1) {
    membershipString = arrayPackages[0];
  } else {
    arrayPackages.map((item, index) => {
      if (index === arrayPackages.length - 1) {
        membershipString += `1 x ${item}`;
      } else {
        membershipString += `1 x ${item} and `;
      }
    });
  }
  return membershipString;
};

const buildMembershipObj = function(arrayPackages) {
  var membershipObj = {};
  if (arrayPackages.length < 1) return;
  arrayPackages.map(item => {
    membershipObj[item] = 1;
  });
  return membershipObj;
};

$('.js-form').each(function () {
  const form = $(this);

  form.on('submit', function (e) {
    e.preventDefault();
    let errorMessage = '';
    let phone = form.find('input[name="phone"]').val();
    const name = form.find('input[name="fullname"]').val();
    const email = form.find('input[name="email"]').val();
    var hasError = false;
    var membership = form.find('input[name="membership"]:checked').val();

    if (!isPhoneValid(phone)) {
      errorMessage += '<p>- Por favor digite seu número com DDD no formato +55xx9xxxxxxxx ou xx9xxxxxxxx</p>'
    }
    if (!name) {
      errorMessage += '<p>- Por favor, preencha as informações completas</p>'
    }
    if (!validateEmail(email)) {
      errorMessage += '<p>- Por favor, insira um formato de e-mail válido</p>'
    }
    if (!membership) {
      errorMessage += '<p>- Por favor, selecione um pacote.</p>'
    }
    if (errorMessage) {
      e.preventDefault();
      form.find('.js-form-errors').html(errorMessage).show();
      const offset = form.find('.js-form-errors').offset().top + form.find('.js-form-errors').innerHeight() - $(window).height() + 3;
      $('html, body').animate({
        scrollTop: offset
      }, 800)
      return;
    }
    form.find('.js-form-errors').html('').hide();

    if (phone[0] === '0') {
      phone = phone.replace('0', '+55');
    }

    if(!hasError) {
      form[0].submit();
    }
  });
});

$('input[name="search"]').val(location.search);

function validateEmail(email) {
  var re = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
  return re.test(String(email).toLowerCase());
}

function isPhoneValid(phone) {
  if (typeof phone !== 'string' || phone.trim() === '') {
    return false;
  }

  // This regular expression checks for the following patterns:
  // 1. Optional: Starts with "+55" (country code), possibly followed by a space.
  // 2. Mandatory: A 2-digit area code.
  // 3. Optional: A space after the area code.
  // 4. Mandatory: A 9-digit phone number that MUST start with '9'.
  // It anchors the match to the beginning (^) and end ($) of the string.
  const brazilianPhoneRegex = /^(\+55\s?)?(\d{2})\s?(9\d{8})$/;

  return brazilianPhoneRegex.test(phone);
}
