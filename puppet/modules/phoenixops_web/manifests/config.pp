class phoenixops_web::config {

  file { '/var/www/html/index.nginx-debian.html':
    ensure => file,
    owner  => 'root',
    group  => 'root',
    mode   => '0644',
    source => 'puppet:///modules/phoenixops_web/index.html',
  }

}
